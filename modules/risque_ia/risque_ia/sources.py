from __future__ import annotations

import io
import math
import shutil
import time
from datetime import timedelta
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import requests
from rasterio.features import geometry_mask, geometry_window
from rasterio.merge import merge
from rasterio.warp import Resampling, calculate_default_transform, reproject
from rasterio.windows import Window, from_bounds

from .common import digest, read_json, record_source, write_json
from .grid import load_grid

WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
DAILY = ["temperature_2m_max", "relative_humidity_2m_mean", "wind_speed_10m_max", "precipitation_sum"]


def fetch_firms(cfg):
    """Archives annuelles publiques NASA NOAA-20/Tunisie, indépendantes de l'équipe."""
    if cfg["firms_product"] != "VIIRS_NOAA20_SP" or cfg["firms_satellite"] != "N20":
        raise ValueError("Téléchargement public prévu pour NOAA-20 SP. Pour une autre série, utiliser import-firms.")
    base = "https://firms.modaps.eosdis.nasa.gov/data/country"
    catalog_url = base + "/yearly_summary_files.txt"
    response = requests.get(catalog_url, timeout=90)
    response.raise_for_status()
    folder = cfg["data_dir"] / "raw" / "firms"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "yearly_summary_files.txt").write_text(response.text, encoding="utf-8")
    catalog = pd.read_csv(io.StringIO(response.text)).set_index("filename")
    missing = []
    for year in sorted(set(cfg["train_years"] + cfg["validation_years"] + cfg["test_years"])):
        filename = f"viirs-jpss1_{year}_Tunisia.csv"
        if filename not in catalog.index:
            missing.append(year)
            print(f"FIRMS : archive annuelle {year} absente du catalogue ; aucune journée négative créée.")
            continue
        url = f"{base}/viirs-jpss1/{year}/{filename}"
        path = folder / filename
        if not path.exists():
            csv_response = requests.get(url, timeout=90)
            csv_response.raise_for_status()
            path.write_bytes(csv_response.content)
        if path.stat().st_size != int(catalog.loc[filename, "size"]):
            raise ValueError(f"Taille d'archive incorrecte : {filename}. Retélécharger ce fichier.")
        for zone in cfg["zones"]:
            import_firms(cfg, path, zone, f"{year}-01-01", f"{year}-12-31", url)
    record_source(cfg, "firms_public_catalog", {"url": catalog_url, "missing_years": missing,
                  "series": "VIIRS NOAA-20 Standard Processing, JPSS-1", "country": "Tunisia",
                  "coverage_basis": "Archives annuelles complètes du catalogue NASA, pas les dates extrêmes des détections.",
                  "known_gaps": "Aucune lacune instrumentale inférée ; intégrer les interruptions connues via --gaps lors d'un nouvel import."})
    if (folder / "coverage.json").exists():
        prepare_firms(cfg)


def fetch_weather(cfg):
    """Une requête par point et année ; chaque JSON réussi est réutilisable."""
    cache = cfg["data_dir"] / "raw" / "weather"
    cache.mkdir(parents=True, exist_ok=True)
    start = pd.Timestamp(cfg["start_date"]) - pd.Timedelta(days=cfg["dry_spell_lookback_days"] + 7)
    end = pd.Timestamp(cfg["end_date"])
    frames, records = [], []
    # Deux zones peuvent partager exactement le même point et donc le même cache.
    for zone, (lon, lat) in cfg["weather_points"].items():
        for year in range(start.year, end.year + 1):
            first, last = max(start, pd.Timestamp(year, 1, 1)), min(end, pd.Timestamp(year, 12, 31))
            params = {"longitude": lon, "latitude": lat, "start_date": str(first.date()),
                      "end_date": str(last.date()), "daily": ",".join(DAILY),
                      "timezone": cfg["timezone"], "models": cfg["weather_model"],
                      "wind_speed_unit": "kmh"}
            import hashlib
            import json
            key = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()[:20]
            path = cache / f"{key}.json"
            if not path.exists():
                response = requests.get(WEATHER_URL, params=params, timeout=90)
                response.raise_for_status()
                body = response.json()
                if "daily" not in body:
                    raise ValueError("Réponse météo sans série daily.")
                write_json(path, body)
                time.sleep(0.3)
            body = read_json(path)
            frame = pd.DataFrame(body["daily"]).rename(columns={"time": "date"})
            frame["zone"] = zone
            frames.append(frame)
            records.append({"zone": zone, "request": params, "file": str(path.relative_to(cfg["data_dir"])),
                            "sha256": digest(path), "returned_point": [body.get("longitude"), body.get("latitude")],
                            "null_rows": int(frame[DAILY].isna().any(axis=1).sum())})
    weather = pd.concat(frames, ignore_index=True).drop_duplicates(["zone", "date"])
    target = cfg["data_dir"] / "processed" / "weather.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    weather.to_csv(target, index=False)
    record_source(cfg, "open_meteo", {"url": WEATHER_URL, "model": cfg["weather_model"],
                  "timezone": cfg["timezone"], "units": "°C, %, km/h, mm", "requests": records,
                  "limitation": "Réanalyse historique ; un point représentatif par zone, commun à plusieurs mailles."})
    print(f"Météo : {len(weather)} jours-points, {weather[DAILY].isna().any(axis=1).sum()} lignes incomplètes.")


def fetch_worldcover(cfg):
    """Lire seulement les fenêtres utiles des COG publics, jamais les tuiles globales entières."""
    folder = cfg["data_dir"] / "raw" / "worldcover"
    folder.mkdir(parents=True, exist_ok=True)
    records = []
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                      GDAL_HTTP_TIMEOUT=90, GDAL_HTTP_MAX_RETRY=2):
        for zone, (west, south, east, north) in cfg["zones"].items():
            paths, urls = [], []
            for lat in range(math.floor(south / 3) * 3, math.floor(north / 3) * 3 + 1, 3):
                for lon in range(math.floor(west / 3) * 3, math.floor(east / 3) * 3 + 1, 3):
                    tile = f"N{lat:02d}E{lon:03d}"
                    url = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
                           f"ESA_WorldCover_10m_2021_v200_{tile}_Map.tif")
                    urls.append(url)
                    path = folder / f"{zone}_{tile}.tif"
                    if not path.exists():
                        with rasterio.open(url) as src:
                            bounds = (max(west, lon), max(south, lat), min(east, lon + 3), min(north, lat + 3))
                            window = from_bounds(*bounds, src.transform).round_offsets().round_lengths()
                            # Garder une marge d'un pixel pour éviter les trous aux coutures.
                            window = Window(window.col_off - 1, window.row_off - 1,
                                            window.width + 2, window.height + 2).intersection(Window(0, 0, src.width, src.height))
                            data = src.read(1, window=window)
                            profile = src.profile.copy()
                            profile.update(driver="GTiff", width=data.shape[1], height=data.shape[0],
                                           transform=src.window_transform(window), count=1, compress="deflate")
                            with rasterio.open(path, "w", **profile) as dst:
                                dst.write(data, 1)
                    paths.append(path)
            datasets = [rasterio.open(path) for path in paths]
            try:
                mosaic, affine = merge(datasets, nodata=0)
            finally:
                for ds in datasets:
                    ds.close()
            height, width = mosaic.shape[1:]
            bounds = rasterio.transform.array_bounds(height, width, affine)
            utm_affine, utm_width, utm_height = calculate_default_transform(4326, 32632, width, height, *bounds, resolution=10)
            output = folder / f"{zone}_utm10m.tif"
            with rasterio.open(output, "w", driver="GTiff", width=utm_width, height=utm_height, count=1,
                               dtype="uint8", crs=32632, transform=utm_affine, nodata=0, compress="deflate") as dst:
                reproject(mosaic[0], rasterio.band(dst, 1), src_transform=affine, src_crs=4326,
                          dst_transform=utm_affine, dst_crs=32632, src_nodata=0, dst_nodata=0,
                          resampling=Resampling.nearest)
            records.append({"zone": zone, "urls": urls, "sha256": digest(output),
                            "crop_files": [str(p.relative_to(cfg["data_dir"])) for p in paths]})
    record_source(cfg, "worldcover", {"year": 2021, "version": "v200", "class_tree": 10,
                  "url": "https://esa-worldcover.org/en/data-access", "extracts": records})
    forest_cover(cfg)


def forest_cover(cfg):
    grid = load_grid(cfg)
    grid["tree_fraction"] = np.nan
    grid["raster_coverage"] = np.nan
    for zone in cfg["zones"]:
        path = cfg["data_dir"] / "raw" / "worldcover" / f"{zone}_utm10m.tif"
        with rasterio.open(path) as src:
            if src.crs.to_epsg() != 32632 or src.res != (10, 10):
                raise ValueError("Le raster analytique doit être en UTM 32N à 10 m.")
            for i, row in grid[grid.zone == zone].iterrows():
                window = geometry_window(src, [row.geometry])
                pixels = src.read(1, window=window, masked=True)
                inside = geometry_mask([row.geometry], pixels.shape, src.window_transform(window), invert=True)
                valid = inside & ~np.ma.getmaskarray(pixels)
                total = int(inside.sum())
                coverage = valid.sum() / total if total else 0
                grid.loc[i, "raster_coverage"] = coverage
                if coverage >= 0.99:
                    grid.loc[i, "tree_fraction"] = float(((pixels.data == 10) & valid).sum() / valid.sum())
    grid.to_crs(4326).to_file(cfg["data_dir"] / "processed" / "GW_IA_CouvertArbore.geojson", driver="GeoJSON")
    selected = grid[grid.tree_fraction.ge(cfg["tree_fraction_min"])].copy()
    if selected.empty:
        raise ValueError("Aucune maille retenue ; contrôler raster et seuil.")
    selected.to_crs(4326).to_file(cfg["data_dir"] / "processed" / "GW_IA_MaillesBoisees.geojson", driver="GeoJSON")
    stats = []
    for zone, group in grid.groupby("zone"):
        stats.append({"zone": zone, "total": len(group), "retained": int(group.tree_fraction.ge(cfg["tree_fraction_min"]).sum()),
                      "missing_cover": int(group.tree_fraction.isna().sum()), "threshold": cfg["tree_fraction_min"]})
    write_json(cfg["output_dir"] / "forest_counts.json", stats)
    print(pd.DataFrame(stats).to_string(index=False))


def import_firms(cfg, csv, zone, utc_start, utc_end, source_url, gaps=None):
    """Couverture attestée par l'utilisateur, jamais inférée depuis les lignes présentes."""
    if zone not in cfg["zones"]:
        raise ValueError(f"Zone inconnue : {zone}")
    start, end = pd.Timestamp(utc_start, tz="UTC"), pd.Timestamp(utc_end, tz="UTC") + pd.Timedelta(days=1)
    if start >= end:
        raise ValueError("Intervalle FIRMS inversé.")
    frame = pd.read_csv(csv, dtype={"acq_time": str})
    normalize_firms(frame, cfg)  # Valider le schéma avant d'enregistrer la couverture.
    folder = cfg["data_dir"] / "raw" / "firms"
    folder.mkdir(parents=True, exist_ok=True)
    hash_value = digest(csv)
    destination = folder / f"{zone}_{hash_value[:16]}.csv"
    if Path(csv).resolve() != destination.resolve():
        shutil.copyfile(csv, destination)
    manifest_path = folder / "coverage.json"
    manifest = read_json(manifest_path) if manifest_path.exists() else []
    entry = {"file": destination.name, "zone": zone, "utc_start": start.isoformat(), "utc_end_exclusive": end.isoformat(),
             "source_url": source_url, "product": cfg["firms_product"], "satellite": cfg["firms_satellite"],
             "sha256": hash_value, "gaps_local_dates": read_json(gaps) if gaps else [],
             "attestation": "Export complet demandé sur cette emprise et cette période ; lacunes connues exclues."}
    manifest = [m for m in manifest if (m["file"], m["zone"]) != (entry["file"], zone)] + [entry]
    write_json(manifest_path, manifest)
    record_source(cfg, "firms", {"url": source_url, "coverage_manifest": "raw/firms/coverage.json",
                  "product": cfg["firms_product"], "confidence": cfg["firms_confidence"],
                  "limitation": "Couverture d'archive attestée, sans garantie d'observation sous les nuages."})
    print(f"CSV importé : {destination.name}. Couverture déclarée, lacunes : {len(entry['gaps_local_dates'])} jours.")


def normalize_firms(frame, cfg, *, processing="standard"):
    frame = frame.copy()
    frame.columns = frame.columns.str.strip().str.lower()
    required = {"latitude", "longitude", "acq_date", "acq_time", "satellite", "instrument", "confidence", "version"}
    if required - set(frame.columns):
        raise ValueError(f"Colonnes FIRMS manquantes : {sorted(required - set(frame.columns))}")
    sat = frame.satellite.astype(str).str.upper().str.replace("NOAA-20", "N20", regex=False)
    instrument = frame.instrument.astype(str).str.upper()
    if len(frame) and not (sat.eq(cfg["firms_satellite"]) & instrument.eq("VIIRS")).all():
        raise ValueError("Le CSV doit contenir uniquement le satellite VIIRS configuré (N20 par défaut).")
    # Le chemin historique reste SP ; NRT exige un appel explicite pour un test provisoire.
    if processing not in {"standard", "nrt"}:
        raise ValueError("Traitement attendu : standard ou nrt.")
    realtime = frame.version.astype(str).str.contains("NRT|URT|RT", case=False)
    if processing == "standard" and realtime.any():
        raise ValueError("Des lignes NRT/RT sont présentes ; utiliser l'archive Standard Processing cohérente.")
    if processing == "nrt" and len(frame) and not frame.version.astype(str).str.upper().str.endswith("NRT").all():
        raise ValueError("Le test NRT provisoire exige uniquement des lignes portant le suffixe NRT.")
    times = frame.acq_time.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(4)
    frame["acquired_utc"] = pd.to_datetime(frame.acq_date.astype(str) + " " + times, format="%Y-%m-%d %H%M", utc=True, errors="raise")
    frame["date_cible"] = frame.acquired_utc.dt.tz_convert(cfg["timezone"]).dt.strftime("%Y-%m-%d")
    for col in ("latitude", "longitude"):
        frame[col] = pd.to_numeric(frame[col], errors="raise")
    if not (frame.latitude.between(-90, 90) & frame.longitude.between(-180, 180)).all():
        raise ValueError("Coordonnées FIRMS invalides.")
    frame = frame[frame.confidence.astype(str).str.lower().isin(cfg["firms_confidence"])].copy()
    if "type" in frame:
        frame = frame[pd.to_numeric(frame["type"], errors="coerce").eq(0)]
    return frame.drop_duplicates(["longitude", "latitude", "acquired_utc", "satellite"])


def prepare_firms(cfg):
    folder = cfg["data_dir"] / "raw" / "firms"
    path = folder / "coverage.json"
    if not path.exists():
        raise ValueError("FIRMS manquant. Télécharger son propre CSV sur https://firms.modaps.eosdis.nasa.gov/download/ puis utiliser import-firms (voir README).")
    manifest, pieces, covered = read_json(path), [], []
    for entry in manifest:
        if entry["product"] != cfg["firms_product"] or entry["satellite"] != cfg["firms_satellite"]:
            raise ValueError("Le manifeste mélange des séries FIRMS différentes.")
        file = folder / entry["file"]
        if digest(file) != entry["sha256"]:
            raise ValueError(f"CSV modifié depuis l'import : {file.name}")
        frame = normalize_firms(pd.read_csv(file, dtype={"acq_time": str}), cfg)
        start, end = pd.Timestamp(entry["utc_start"]), pd.Timestamp(entry["utc_end_exclusive"])
        w, s, e, n = cfg["zones"][entry["zone"]]
        frame = frame[frame.longitude.between(w, e) & frame.latitude.between(s, n)
                      & frame.acquired_utc.ge(start) & frame.acquired_utc.lt(end)].copy()
        frame["zone"] = entry["zone"]
        pieces.append(frame)
        local_dates = pd.date_range(start.tz_convert(cfg["timezone"]).normalize(), end.tz_convert(cfg["timezone"]).normalize(), freq="D")
        for local in local_dates:
            # Les deux minuits doivent être couverts : le dernier jour UTC ne couvre pas le premier jour local complet.
            if local.tz_convert("UTC") >= start and (local + pd.DateOffset(days=1)).tz_convert("UTC") <= end:
                if str(local.date()) not in entry["gaps_local_dates"]:
                    covered.append({"zone": entry["zone"], "date_cible": str(local.date())})
    coverage = pd.DataFrame(covered, columns=["zone", "date_cible"]).drop_duplicates()
    # Une lacune déclarée dans n'importe quel extrait reste exclue, même en cas de chevauchement.
    gaps = {(e["zone"], day) for e in manifest for day in e["gaps_local_dates"]}
    coverage = coverage.loc[pd.Series([tuple(row) not in gaps for row in coverage.itertuples(index=False, name=None)], index=coverage.index, dtype=bool)]
    detections = pd.concat(pieces, ignore_index=True).drop_duplicates(["zone", "longitude", "latitude", "acquired_utc", "satellite"])
    grid = load_grid(cfg)
    points = gpd.GeoDataFrame(detections, geometry=gpd.points_from_xy(detections.longitude, detections.latitude), crs=4326).to_crs(32632)
    joined = gpd.sjoin(points, grid[["cell_id", "zone", "geometry"]].rename(columns={"zone": "grid_zone"}), how="inner", predicate="intersects")
    joined = joined[joined.zone.eq(joined.grid_zone)].sort_values("cell_id")
    # Un point exactement sur une frontière appartient à la maille d'identifiant le plus petit.
    joined = joined.drop_duplicates(["zone", "longitude", "latitude", "acquired_utc", "satellite"])
    joined = joined.merge(coverage, on=["zone", "date_cible"], how="inner")
    out = cfg["data_dir"] / "processed"
    coverage.to_csv(out / "firms_coverage.csv", index=False)
    columns = ["cell_id", "zone", "date_cible", "longitude", "latitude", "confidence", "acquired_utc"]
    joined[columns].to_csv(out / "firms_detections.csv", index=False)
    write_json(cfg["output_dir"] / "firms_availability.json", {
        "covered_zone_days": len(coverage), "filtered_unique_assigned_detections": len(joined),
        "known_gap_zone_days": len(gaps), "coverage_by_year_zone": coverage.assign(year=coverage.date_cible.str[:4]).groupby(["zone", "year"]).size().rename("days").reset_index().to_dict("records")})
    print(f"FIRMS : {len(joined)} détections retenues ; {len(coverage)} journées-zones couvertes.")
