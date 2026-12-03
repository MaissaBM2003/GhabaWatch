"""Common configuration, geospatial I/O and HTTP settings."""
import json
import logging
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import geopandas as gpd
import requests
import yaml
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from shapely.geometry import box
from urllib3.util import Retry

MODULE = Path(__file__).resolve().parents[1]


def load_settings() -> dict:
    load_dotenv(MODULE / ".env")
    with (MODULE / "config/settings.yaml").open(encoding="utf-8") as stream:
        settings = yaml.safe_load(stream)
    logging.basicConfig(level=settings["logging"], format="%(levelname)s %(message)s")
    return settings


def data_dir(settings: dict) -> Path:
    return Path(os.environ.get("GW_DATA_DIR") or MODULE.parents[1] / settings["paths"]["data"])


def output_dir(settings: dict) -> Path:
    return Path(os.environ.get("GW_OUTPUT_DIR") or MODULE / settings["paths"]["outputs"])


def zone_shapes(settings: dict, buffer_m: float = 0) -> gpd.GeoSeries:
    polygons = {key: box(b["west"], b["south"], b["east"], b["north"])
                for key, b in settings["areas"].items()}
    zones = gpd.GeoSeries(polygons, crs=settings["crs"]["geographic"])
    if buffer_m:
        return zones.to_crs(settings["crs"]["metric"]).buffer(buffer_m).to_crs(zones.crs)
    return zones


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(payload, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def write_geojson(path: Path, frame: gpd.GeoDataFrame) -> None:
    write_json(path, json.loads(frame.to_crs(4326).to_json(drop_id=True, na="null")))


def http_session() -> requests.Session:
    session = requests.Session()
    retries = Retry(total=2, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    session.mount("https://", HTTPAdapter(max_retries=retries))
    session.headers["User-Agent"] = "GhabaWatch/0.1 (SUPCOM academic prototype)"
    return session


def get_json(session: requests.Session, url: str, **params) -> dict:
    with session.get(url, params=params, timeout=(8, 60)) as response:
        response.raise_for_status()
        data = response.json()
    if "error" in data:
        raise RuntimeError(f"Service {url} : {data['error'].get('message', 'erreur API')}")
    return data
