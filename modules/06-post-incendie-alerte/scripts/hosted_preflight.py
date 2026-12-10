"""Build the Notebook 03 upload bundle or check the running ArcGIS workspace."""
import argparse
from contextlib import closing
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sqlite3
import sys
from zipfile import ZIP_DEFLATED, ZipFile

from .config import MODULE

RUNTIME_FILES = (
    "scripts/__init__.py", "scripts/config.py", "scripts/alert_storage.py", "scripts/detect_nearby_fires.py",
    "scripts/download_fires.py", "scripts/download_villages.py", "scripts/historical_villages.py",
    "scripts/run_alert_pipeline.py", "scripts/send_alert.py", "scripts/hosted_preflight.py",
    "config/settings.yaml", "notebooks/03_fire_alert.ipynb", "demo/villages_historical.geojson",
    "demo/villages_historical.manifest.json", "requirements-hosted.txt",
)
DISTRIBUTIONS = ("arcgis", "geopandas", "numpy", "packaging", "pandas", "pyproj", "shapely",
                 "requests", "python-dotenv", "PyYAML")


def bundle(destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, mode="x", compression=ZIP_DEFLATED) as archive:
        for name in RUNTIME_FILES:
            archive.write(MODULE / name, name)


def check(persistence: str | None, *, require_arcgis: bool) -> dict:
    if sys.version_info < (3, 11):
        raise RuntimeError("Python 3.11 ou supérieur requis")
    from .config import load_settings
    from .detect_nearby_fires import find_alerts
    from .run_alert_pipeline import synthetic

    settings = load_settings()
    from packaging.requirements import Requirement

    versions = {name: version(name) for name in DISTRIBUTIONS if require_arcgis or name != "arcgis"}
    for line in (MODULE / "requirements-hosted.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            requirement = Requirement(line)
            if versions[requirement.name] not in requirement.specifier:
                raise RuntimeError(f"Version incompatible : {requirement.name}")
    if require_arcgis:
        from arcgis.gis import GIS
        if not callable(GIS):
            raise RuntimeError("ArcGIS API for Python indisponible")
    if len(find_alerts(*synthetic(settings), settings, "SYNTHETIC_TEST")) != 1:
        raise RuntimeError("Index spatial ou environnement géométrique incompatible")
    for name in ("GW_DATA_DIR", "GW_OUTPUT_DIR"):
        if name not in os.environ or not Path(os.environ[name]).is_absolute():
            raise ValueError(f"Définir {name} vers un chemin absolu de workspace")
    marker = Path(os.environ["GW_DATA_DIR"]) / "workspace_probe.sqlite3"
    if persistence == "write":
        marker.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(marker)) as connection, connection:
            connection.execute("CREATE TABLE IF NOT EXISTS probe (id INTEGER PRIMARY KEY)")
            connection.execute("INSERT OR IGNORE INTO probe VALUES (1)")
    elif persistence == "verify":
        with closing(sqlite3.connect(marker.as_uri() + "?mode=ro", uri=True)) as connection:
            if connection.execute("SELECT id FROM probe").fetchall() != [(1,)]:
                raise RuntimeError("Marqueur SQLite absent après redémarrage")
    return {"python": platform.python_version(), "packages": versions, "sqlite": sqlite3.sqlite_version,
            "spatial_query": "ok", "workspace_probe": persistence}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--persistence", choices=("write", "verify"))
    args = parser.parse_args()
    if args.bundle:
        bundle(args.bundle)
        print(args.bundle)
    else:
        print(json.dumps(check(args.persistence, require_arcgis=True), indent=2))


if __name__ == "__main__":
    main()
