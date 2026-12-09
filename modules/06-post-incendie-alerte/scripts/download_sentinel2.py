"""Discover Sentinel-2 L2A pairs and download selected CDSE assets."""
import argparse
from datetime import date, timedelta
import hashlib
from itertools import product
import logging
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
from tempfile import NamedTemporaryFile
from urllib.parse import quote, urlsplit
from uuid import UUID
import zipfile

import pandas as pd
import requests
from shapely import wkt
from shapely.geometry import shape

from .aoi import load_aoi
from .config import data_dir, file_sha256, get_json, http_session, load_settings, path_within, write_json


def discover(settings: dict, session, periods: dict | None = None) -> list[dict]:
    cfg = settings["sentinel2"]
    aoi = load_aoi(settings)
    event = settings["event"]["dates"]
    earliest_after = settings["event"]["earliest_postfire_date"]
    records = []
    for period, (start, end) in (periods or {key: cfg[key] for key in ("before", "after")}).items():
        until = date.fromisoformat(end) + timedelta(days=1)
        filters = (
            "Collection/Name eq 'SENTINEL-2' and contains(Name,'_MSIL2A_')"
            f" and ContentDate/Start ge {start}T00:00:00Z and ContentDate/Start lt {until}T00:00:00Z"
            f" and OData.CSC.Intersects(area=geography'SRID=4326;{aoi.envelope.wkt}')"
        )
        url, params = cfg["catalogue"], {"$filter": filters, "$expand": "Attributes", "$top": 100}
        while url:
            page = get_json(session, url, **params)
            for item in page["value"]:
                footprint = item.get("GeoFootprint") or item.get("Geofootprint")
                if footprint:
                    footprint = shape(footprint)
                elif item.get("Footprint"):
                    footprint = wkt.loads(item["Footprint"].split(";", 1)[-1].strip("'"))
                else:
                    continue
                if not footprint.intersects(aoi):
                    continue
                attrs = {a["Name"]: a["Value"] for a in item.get("Attributes", [])}
                tile = re.search(r"_T(\d{2}[A-Z]{3})_", item["Name"])
                acquired = item["ContentDate"]["Start"]
                boundary = event[0] if period == "before" else event[1]
                records.append(dict(
                    period=period, product_id=item["Id"], name=item["Name"], acquisition=acquired,
                    platform=item["Name"].split("_")[0], tile=tile[1] if tile else "",
                    level="L2A", cloud_cover=attrs.get("cloudCover"), size_bytes=item.get("ContentLength"),
                    footprint=footprint.wkt, aoi_fraction=aoi.intersection(footprint).area / aoi.area,
                    online=bool(item.get("Online")), gap_days=abs((date.fromisoformat(acquired[:10])
                                                                 - date.fromisoformat(boundary)).days),
                    eligible_for_pair=(acquired[:10] < event[0] if period == "before"
                                       else acquired[:10] >= earliest_after),
                    window_start=start, window_end=end,
                ))
            url, params = page.get("@odata.nextLink"), {}
            if url and urlsplit(url).netloc != urlsplit(cfg["catalogue"]).netloc:
                raise ValueError("Lien de pagination CDSE inattendu")
    records = list({(row["period"], row["product_id"]): row for row in records}.values())

    def score(row):
        cloud = row["cloud_cover"] if row["cloud_cover"] is not None else 100
        return (not row["eligible_for_pair"], not row["online"], row["aoi_fraction"] < 0.99999,
                cloud > cfg["max_cloud_cover"], row["gap_days"], cloud, row["name"])

    pairs = product([r for r in records if r["period"] == "before" and r["eligible_for_pair"]],
                    [r for r in records if r["period"] == "after" and r["eligible_for_pair"]])
    best = min(pairs, key=lambda pair: (
        sum(not r["online"] for r in pair), sum(r["aoi_fraction"] < 0.99999 for r in pair),
        not pair[0]["tile"] or pair[0]["tile"] != pair[1]["tile"],
        *(sum(score(r)[i] for r in pair) for i in (3, 4, 5)), pair[0]["name"], pair[1]["name"],
    ), default=())
    selected = {row["product_id"] for row in best}
    for row in records:
        row["preferred_pair"] = row["product_id"] in selected
    records.sort(key=lambda row: (row["period"] != "before", not row["preferred_pair"], score(row)))
    for rank, row in enumerate(records, 1):
        row["rank"] = rank
    path = data_dir(settings) / "processed/sentinel2_candidates.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records, columns=["rank", "period", "preferred_pair", "product_id", "name", "acquisition",
                                  "platform", "tile", "level", "cloud_cover", "size_bytes", "footprint",
                                  "aoi_fraction", "online", "eligible_for_pair", "gap_days",
                                  "window_start", "window_end"]).to_csv(
                                      path, index=False)
    return records


def token(cfg: dict, session) -> str:
    if value := os.getenv("CDSE_ACCESS_TOKEN"):
        return value
    params = {"client_id": "cdse-public"}
    if refresh := os.getenv("CDSE_REFRESH_TOKEN"):
        params.update(grant_type="refresh_token", refresh_token=refresh)
    elif os.getenv("CDSE_USERNAME") and os.getenv("CDSE_PASSWORD"):
        params.update(grant_type="password", username=os.environ["CDSE_USERNAME"],
                      password=os.environ["CDSE_PASSWORD"])
        if otp := os.getenv("CDSE_TOTP"):
            params["totp"] = otp
    else:
        raise ValueError("Configurer CDSE_ACCESS_TOKEN, CDSE_REFRESH_TOKEN ou CDSE_USERNAME et CDSE_PASSWORD")
    with session.post(cfg["token_url"], data=params, timeout=(8, 30), allow_redirects=False) as response:
        if response.status_code != 200:
            raise RuntimeError(f"Authentification CDSE refusée (HTTP {response.status_code})")
        return response.json()["access_token"]


def node_assets(session, base_url: str, product_name: str) -> list[tuple[str, str, int]]:
    """Walk the SAFE metadata and granule R20m branches only."""
    if not re.fullmatch(r"[\w.-]+\.SAFE", product_name):
        raise ValueError("Nom SAFE inattendu")
    wanted = []

    def visit(url: str, parts: tuple[str, ...] = ()):
        for node in get_json(session, url + "/Nodes")["result"]:
            name = node["Name"]
            if not re.fullmatch(r"[\w.-]+", name) or name in {".", ".."}:
                raise ValueError("Nom d’actif CDSE invalide")
            child = url + f"/Nodes({quote(name)})"
            path = (*parts, name)
            if node.get("ChildrenNumber", 0) and (
                name in {product_name, "GRANULE", "IMG_DATA", "R20m"} or parts[-1:] == ("GRANULE",)
            ):
                visit(child, path)
            elif name == "MTD_MSIL2A.xml" or re.search(r"_(B8A|B12|SCL)_20m\.jp2$", name):
                wanted.append(("/".join(path), child + "/$value", int(node.get("ContentLength") or 0)))

    visit(base_url)
    names = [name for name, _, _ in wanted]
    if (sum(n.endswith("MTD_MSIL2A.xml") for n in names) != 1
            or any(sum(n.endswith(f"_{band}_20m.jp2") for n in names) != 1 for band in ("B8A", "B12", "SCL"))):
        raise ValueError("Inventaire SAFE incomplet ou ambigu. Utiliser --archive ou Copernicus Browser.")
    if not all(name.startswith(product_name + "/") for name in names):
        raise ValueError("Arborescence SAFE inattendue")
    return wanted


def transfer(session, url: str, path: Path, bearer: str, size: int = 0) -> str:
    """Stage downloads atomically; validate byte counts and record a SHA-256."""
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_name(path.name + ".part")
    try:
        for attempt in range(2):
            digest = hashlib.sha256()
            try:
                with session.get(url, headers={"Authorization": f"Bearer {bearer}"},
                                 stream=True, timeout=(8, 90)) as response:
                    response.raise_for_status()
                    with staging.open("wb") as stream:
                        for chunk in response.iter_content(1024 * 1024):
                            stream.write(chunk)
                            digest.update(chunk)
                    length = staging.stat().st_size
                    announced = int(response.headers.get("Content-Length", 0))
                    if not length or (size and length != size) or (announced and length != announced):
                        raise OSError("Taille du fichier CDSE inattendue")
                staging.replace(path)
                return digest.hexdigest()
            except (requests.RequestException, OSError) as error:
                if attempt:
                    raise RuntimeError(f"Échec du téléchargement CDSE : {path.name}") from error
    finally:
        staging.unlink(missing_ok=True)


def extract_safe(archive: Path, destination: Path, product_name: str) -> None:
    """Validate archive CRCs and extract only the required files."""
    with zipfile.ZipFile(archive) as bundle:
        required = []
        for entry in bundle.infolist():
            path = PurePosixPath(entry.filename)
            if (not path.parts or path.is_absolute() or ".." in path.parts or "\\" in entry.filename
                    or any(":" in part for part in path.parts) or stat.S_ISLNK(entry.external_attr >> 16)):
                raise ValueError("Chemin ZIP non sûr")
            if path.parts[0] == product_name and (
                path.name == "MTD_MSIL2A.xml" or re.search(r"_(B8A|B12|SCL)_20m\.jp2$", path.name)
            ):
                required.append((entry, path))
        names = [path.name for _, path in required]
        if (names.count("MTD_MSIL2A.xml") != 1 or
                any(sum(name.endswith(f"_{band}_20m.jp2") for name in names) != 1
                    for band in ("B8A", "B12", "SCL"))):
            raise ValueError("Archive SAFE incomplète ou ambiguë")
        targets = [(entry, path_within(destination, Path(*path.parts))) for entry, path in required]
        for entry, out in targets:
            maximum = 16 * 1024**2 if out.suffix == ".xml" else 256 * 1024**2
            if not 0 < entry.file_size <= maximum:
                raise ValueError("Taille d’actif SAFE hors limites")
        for entry, out in targets:
            out.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=out.parent, delete=False) as target:
                temporary = Path(target.name)
                try:
                    with bundle.open(entry) as source:
                        shutil.copyfileobj(source, target)
                    target.close()
                    temporary.replace(out)
                finally:
                    target.close()
                    temporary.unlink(missing_ok=True)


def download(settings: dict, session, row: dict, *, apply: bool, archive: bool = False) -> None:
    cfg = settings["sentinel2"]
    product_id = UUID(row["product_id"])
    name = row["name"]
    if not re.fullmatch(r"[\w.-]+\.SAFE", name) or row["period"] not in {"before", "after"}:
        raise ValueError("Produit CDSE invalide")
    root = path_within(data_dir(settings), Path(settings["paths"]["sentinel2"]) / row["period"])
    manifest = path_within(root, Path(name) / "ghabawatch_download.json")
    if manifest.is_file():
        from .preprocess import find_acquisition

        try:
            scene = find_acquisition(root / name, cfg)
            cached = scene.metadata["cdse"]
            if (cached["product_id"] == str(product_id)
                    and all(path.is_file() and path.stat().st_size > 0 for path in scene.bands.values())
                    and cached["sha256"]
                    and all(file_sha256(path_within(root, asset)) == expected
                            for asset, expected in cached["sha256"].items())):
                logging.info("Produit déjà acquis : %s", name)
                return
        except (OSError, KeyError, ValueError):
            logging.warning("Cache SAFE incomplet : %s", name)
    if not row["online"]:
        raise ValueError(f"Produit hors ligne : {name}")
    url = f"{cfg['download']}({product_id})"
    assets = [(name + ".zip", url + "/$value", 0)] if archive else node_assets(session, url, name)
    for asset, _, size in assets:
        print(f"{name} | {asset} | {size or row['size_bytes']} octets (estimation)")
    if not apply:
        return
    bearer = token(cfg, session)
    checksums = {asset: transfer(session, href, path_within(root, asset), bearer, size)
                 for asset, href, size in assets}
    if archive:
        extract_safe(root / assets[0][0], root, name)
    write_json(manifest, row | {"download_mode": "archive" if archive else "assets", "sha256": checksums})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", nargs=2, metavar=("START", "END"))
    parser.add_argument("--after", nargs=2, metavar=("START", "END"))
    parser.add_argument("--reason", help="Motif scientifique d’un changement de fenêtre")
    parser.add_argument("--download", nargs=2, metavar=("BEFORE_ID", "AFTER_ID"))
    parser.add_argument("--apply", action="store_true", help="Autorise les transferts annoncés")
    parser.add_argument("--archive", action="store_true", help="Télécharge un ZIP par produit")
    args = parser.parse_args()
    settings = load_settings()
    periods = {key: getattr(args, key) or settings["sentinel2"][key] for key in ("before", "after")}
    if (args.before or args.after) and not args.reason:
        parser.error("--reason est requis pour une fenêtre modifiée")
    for phase, (start, end) in periods.items():
        if date.fromisoformat(start) > date.fromisoformat(end):
            parser.error(f"Fenêtre {phase} inversée")
    with http_session() as session:
        records = discover(settings, session, periods)
        write_json(data_dir(settings) / "processed/sentinel2_search.json",
                   {"windows": periods, "reason": args.reason, "candidates": len(records),
                    "earliest_postfire_date": settings["event"]["earliest_postfire_date"]})
        for row in records:
            print(row["rank"], row["period"], row["acquisition"], row["product_id"], row["name"])
        if args.download:
            selected = [next((r for r in records if r["period"] == phase and r["product_id"] == uid), None)
                        for phase, uid in zip(("before", "after"), args.download)]
            if any(row is None for row in selected):
                parser.error("Les deux identifiants doivent figurer dans leurs fenêtres respectives")
            for row in selected:
                download(settings, session, row, apply=args.apply, archive=args.archive)


if __name__ == "__main__":
    main()
