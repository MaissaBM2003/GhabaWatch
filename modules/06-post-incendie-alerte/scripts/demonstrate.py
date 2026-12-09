"""Run the Bargou academic demonstration from local, read-only inputs."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
from tempfile import mkdtemp

import geopandas as gpd
import rasterio
from shapely.geometry import LineString

from .burn_figures import FILES, figure, write_figures
from .config import MODULE, data_dir, file_sha256, load_settings, path_within, write_json
from .historical_villages import SNAPSHOT, load_frozen
from .prepare_publication import package
from .preprocess import find_acquisition
from .publish_arcgis import popup, prepare
from .run_alert_pipeline import replay_fires, run
from .send_alert import message

SCIENTIFIC = ("valid_pixel_mask.tif", "nbr_before.tif", "nbr_after.tif", "dnbr.tif",
              "burn_severity.tif", "burn_statistics.csv", "burn_severity.geojson")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def copy_inputs(settings: dict, source: Path, target: Path) -> None:
    archive = source / "raw/firms"
    files = [path_within(archive, name) for name in settings["firms"]["files"].values()]
    sentinel = path_within(source, settings["paths"]["sentinel2"])
    for phase in ("before", "after"):
        scene = find_acquisition(sentinel / phase, settings["sentinel2"])
        cdse = scene.metadata["cdse"]
        for name, digest in cdse["sha256"].items():
            file = path_within(sentinel / phase, name)
            if file_sha256(file) != digest:
                raise ValueError(f"Entrée Sentinel-2 corrompue : {file.name}")
            files.append(file)
        files.extend(p for p in (sentinel / phase).rglob("ghabawatch_download.json"))
    for file in dict.fromkeys(files):
        output = target / file.relative_to(source)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, output)


def command(name: str, *args: str) -> None:
    subprocess.run([sys.executable, "-m", f"scripts.{name}", *args], cwd=MODULE, check=True,
                   stdout=subprocess.DEVNULL)


def execute(name: str, scratch: Path) -> None:
    from ipykernel.kernelspec import install
    from nbclient import NotebookClient
    import nbformat

    prefix = scratch / "kernel"
    if not prefix.exists():
        install(prefix=str(prefix), kernel_name="ghabawatch-demo")
    os.environ["JUPYTER_PATH"] = str(prefix / "share/jupyter")
    notebook = nbformat.read(MODULE / "notebooks" / name, as_version=4)
    NotebookClient(notebook, kernel_name="ghabawatch-demo", timeout=240,
                   resources={"metadata": {"path": str(MODULE)}}).execute(
                       env=os.environ | {"MPLBACKEND": "module://matplotlib_inline.backend_inline"})
    print(f"Notebook exécuté : {name}", flush=True)


def scientific_evidence(settings: dict, science: Path) -> dict:
    root = data_dir(settings)
    burn = science / "burn"
    event = read_json(root / "processed/bargou_event_metadata.json")
    aoi = path_within(root, settings["paths"]["aoi"])
    files = [burn / name for name in SCIENTIFIC]
    rasters = {}
    for file in files:
        if file.suffix != ".tif":
            continue
        with rasterio.open(file) as image:
            rasters[file.name] = {"pixel_sha256": sha256(image.read(1).tobytes()).hexdigest(),
                                  "shape": list(image.shape), "crs": str(image.crs),
                                  "transform": list(image.transform), "dtype": image.dtypes[0],
                                  "nodata": str(image.nodata)}
    return {"aoi": event["aoi"], "aoi_geojson_sha256": file_sha256(aoi),
            "firms_event_sha256": file_sha256(root / "processed" / settings["event"]["filename"]),
            "firms_zones_sha256": file_sha256(root / "processed/firms_zone_summary.csv"),
            "firms_archive_rows": event["archive_rows"], "firms_event_detections": event["detections"],
            "artifacts_sha256": {file.name: file_sha256(file) for file in files},
            "raster_arrays": rasters, "validation": read_json(burn / "burn_validation.json")}


def historical_map(settings: dict, pairs: gpd.GeoDataFrame, destination: Path) -> None:
    metric = settings["crs"]["metric"]
    villages, _ = load_frozen(settings)
    villages = villages[villages.zone.eq(settings["event"]["zone"])].to_crs(metric)
    joined = pairs.to_crs(metric)
    fires = replay_fires(settings).to_crs(metric)
    village_points = villages.set_index("village_id").geometry
    lines = [LineString([fire, village_points.loc[village_id]])
             for fire, village_id in zip(joined.geometry, joined.village_id, strict=True)]
    affected = villages[villages.village_id.isin(joined.village_id)]
    images = {}
    with figure(images, "historical_proximity.png", (10, 7)) as (fig, ax):
        gpd.GeoSeries(lines, crs=metric).plot(ax=ax, color="#b58b69", alpha=.38, linewidth=.8)
        fires.plot(ax=ax, color="#a84220", markersize=13, label="Détections VIIRS")
        villages.plot(ax=ax, color="#2d6986", edgecolor="white", markersize=44, label="Localités OSM")
        affected.plot(ax=ax, color="#157a53", marker="D", edgecolor="white", markersize=78,
                      label="Localités à moins de 2 km")
        for row in affected.itertuples():
            count = int(joined.village_id.eq(row.village_id).sum())
            ax.annotate(f"{row.name} · {count} paires", (row.geometry.x, row.geometry.y), xytext=(6, 9),
                        textcoords="offset points", fontsize=9, weight="bold",
                        bbox={"facecolor": "white", "edgecolor": "none", "alpha": .9})
        start, end = settings["event"]["dates"]
        fig.suptitle("Bargou · points chauds et localités", weight="bold", fontsize=16)
        ax.set_title(f"Rejeu historique du {start} au {end} · NASA FIRMS / © OpenStreetMap contributors (ODbL)",
                     fontsize=9)
        ax.set(xlabel="Est UTM 32N (m)", ylabel="Nord UTM 32N (m)")
        ax.ticklabel_format(useOffset=False, style="plain")
        ax.grid(alpha=.2)
        ax.legend(loc="lower right")
    write_figures(destination, images)


def demo(settings: dict, source: Path, destination: Path, *, notebooks: bool) -> dict:
    source = source.resolve()
    destination = destination.resolve()
    if destination.is_relative_to(source) or source.is_relative_to(destination):
        raise ValueError("Choisir un dossier de démonstration distinct des données d’origine")
    if destination.exists():
        raise FileExistsError("Choisir un nouveau dossier de démonstration")
    scratch = Path(mkdtemp(prefix="ghabawatch-demo-")).resolve()
    print(f"Espace de calcul : {scratch}", flush=True)
    os.environ.update(PYTHON_DOTENV_DISABLED="1", GW_MODULE_DIR=str(MODULE), DRY_RUN="true",
                      GW_ALERT_MODE="SYNTHETIC_TEST", MPLBACKEND="Agg",
                      IPYTHONDIR=str(scratch / "ipython"), JUPYTER_CONFIG_DIR=str(scratch / "jupyter"),
                      JUPYTER_RUNTIME_DIR=str(scratch / "runtime"), MPLCONFIGDIR=str(scratch / "matplotlib"))
    print("Copie des entrées locales et vérification des empreintes Sentinel-2.", flush=True)
    for label in ("A", "B") if notebooks else ("A",):
        copy_inputs(settings, source, scratch / label / "data")
    science = scratch / "A/out"
    os.environ.update(GW_DATA_DIR=str(scratch / "A/data"), GW_OUTPUT_DIR=str(science))
    print("Workflow A : exploration, bilan et audit.", flush=True)
    for script in ("explore_firms", "run_burn_pipeline", "audit_burn"):
        command(script)
    evidence = scientific_evidence(settings, science)
    if notebooks:
        os.environ.update(GW_DATA_DIR=str(scratch / "B/data"), GW_OUTPUT_DIR=str(scratch / "B/out"))
        for label in ("B", "C"):
            for name in ("01_exploration_data.ipynb", "02_burn_severity.ipynb"):
                execute(name, scratch)
            command("audit_burn")
            if scientific_evidence(settings, scratch / "B/out") != evidence:
                raise ValueError(f"Workflow {label} différent du workflow A")
        os.environ.update(GW_DATA_DIR=str(scratch / "A/data"), GW_OUTPUT_DIR=str(science))
    processed = data_dir(settings) / "processed"
    summary_path = science / "alerts/historical_replay/run_summary.json"
    print("Rejeu historique dans deux processus successifs.", flush=True)
    first_and_second = []
    for _ in range(2):
        command("run_alert_pipeline", "--mode", "HISTORICAL_REPLAY")
        first_and_second.append(read_json(summary_path))
    first, second = first_and_second
    if not (first["alerts"] > 0 and first["alerts"] == first["simulated"] == second["duplicates"]
            and second["simulated"] == first["sent"] == second["sent"] == 0
            and first["alerts_geojson_sha256"] == second["alerts_geojson_sha256"]):
        raise ValueError("Le rejeu ne démontre pas la déduplication attendue")
    alert_file = summary_path.with_name("alerts.geojson")
    pairs = gpd.read_file(alert_file)
    thresholds = {str(d): run(settings, "SYNTHETIC_TEST", distance=d)["alerts"]
                  for d in (1500, 1999, 2000, 2001)}
    if list(thresholds.values()) != [1, 1, 0, 0]:
        raise ValueError("Seuil strict de 2 km incorrect")
    if notebooks:
        os.environ["GW_ALERT_MODE"] = "HISTORICAL_REPLAY"
        execute("03_fire_alert.ipynb", scratch)
        os.environ.update(GW_ALERT_MODE="SYNTHETIC_TEST", GW_SYNTHETIC_DISTANCE="1500",
                          GW_OUTPUT_DIR=str(scratch / "notebook-03/out"),
                          GW_DATA_DIR=str(scratch / "notebook-03/data"))
        execute("03_fire_alert.ipynb", scratch)
        os.environ.update(GW_DATA_DIR=str(scratch / "A/data"), GW_OUTPUT_DIR=str(science))
    if (data_dir(settings) / settings["paths"]["history"]).exists():
        raise RuntimeError("Un fichier d’historique live a été créé pendant la démonstration")
    with sqlite3.connect((processed / "alerts_historical_replay.sqlite3").as_uri() + "?mode=ro", uri=True) as history:
        history_states = dict(history.execute("SELECT state, count(*) FROM alerts GROUP BY state"))

    destination.mkdir(parents=True)
    burn = science / "burn"
    figures = read_json(burn / "burn_figures.json")
    for name in FILES:
        shutil.copy2(Path(figures[name]), destination / name)
    for name in ("burn_validation.json", "burn_statistics.csv"):
        shutil.copy2(burn / name, destination / name)
    for path in (path_within(data_dir(settings), settings["paths"]["aoi"]),
                 processed / "bargou_event_metadata.json", processed / "firms_zone_summary.csv",
                 SNAPSHOT.with_suffix(".manifest.json")):
        shutil.copy2(path, destination / path.name)
    historical_map(settings, pairs, destination)
    shutil.copy2(alert_file, destination / "historical_alerts.geojson")
    sample = message(pairs.iloc[0].drop(labels="geometry").to_dict())
    (destination / "notification_simulee.txt").write_text(
        f"{sample['Subject']}\nMessage-ID : {sample['Message-ID']}\n\n{sample.get_content()}",
        encoding="utf-8")
    publication = scratch / "publication"
    layers = package(settings, burn, SNAPSHOT, publication)
    for file in publication.iterdir():
        shutil.copy2(file, destination / file.name)
    previews, records = prepare(settings, "Alerts", alert_file, allow_replay=True)
    write_json(destination / "GW_PostFire_Alerts.historical.preview.json",
               {"mode": "historical_preview", "features": len(records), "definition": previews,
                "popupInfo": popup("Alerts")})
    metadata = read_json(burn / "burn_analysis_metadata.json")
    packages = ("affine", "geopandas", "matplotlib", "numpy", "pandas", "pyproj", "rasterio",
                "shapely", "requests", "ipykernel", "nbclient")
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=MODULE, capture_output=True, text=True, check=False)
    sources = [*sorted((MODULE / "scripts").glob("*.py")), *sorted((MODULE / "notebooks").glob("*.ipynb"))]
    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "workspace": str(scratch),
        "python": platform.python_version(), "packages": {name: version(name) for name in packages},
        "git_base_revision": git.stdout.strip() if git.returncode == 0 else None,
        "working_sources_sha256": {p.relative_to(MODULE).as_posix(): file_sha256(p) for p in sources},
        "config_sha256": file_sha256(MODULE / "config/settings.yaml"),
        "workflow_equality": ["A", "B", "C"] if notebooks else ["A"],
        "science": evidence,
        "sentinel2": {phase: {key: metadata[phase]["cdse"][key] for key in
                            ("product_id", "name", "sha256")} for phase in ("before", "after")},
        "osm_snapshot_sha256": first["village_snapshot_sha256"],
        "historical": {"first": first, "second": second, "sqlite_states": history_states,
                       "pairs_by_village": pairs.groupby("village_name").size().to_dict()},
        "synthetic_threshold": thresholds, "publication_preview": layers,
        "bundle_sha256": {p.name: file_sha256(p) for p in sorted(destination.iterdir())},
    }
    write_json(destination / "execution_manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-data", type=Path)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--verify-notebooks", action="store_true")
    args = parser.parse_args()
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    settings = load_settings()
    result = demo(settings, args.source_data or data_dir(settings), args.package,
                  notebooks=args.verify_notebooks)
    validation = result["science"]["validation"]
    print(json.dumps({"manifest": str(args.package / "execution_manifest.json"),
                      "workflow_equality": result["workflow_equality"],
                      "aoi_sha256": validation["aoi"]["geometry_sha256"],
                      "affected_ha": validation["potentially_affected_ha"],
                      "pairs": result["historical"]["first"]["alerts"],
                      "duplicates": result["historical"]["second"]["duplicates"],
                      "synthetic_threshold": result["synthetic_threshold"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
