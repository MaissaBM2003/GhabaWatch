"""Build and verify the normalized, offline OSM reference for historical replay."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

import geopandas as gpd

from .config import MODULE, file_sha256, load_settings, write_geojson, write_json, zone_shapes
from .detect_nearby_fires import point_layer
from .download_villages import COLUMNS, OSM_SOURCE, normalize_villages, overpass_query

SNAPSHOT = MODULE / "demo/villages_historical.geojson"


def freeze(settings: dict, cache: Path, destination: Path) -> dict:
    manifest_path = destination.with_suffix(".manifest.json")
    if destination.exists() or manifest_path.exists():
        raise FileExistsError("Choisir une nouvelle destination pour la révision du jeu OSM")
    raw = json.loads(cache.read_text(encoding="utf-8"))
    query = overpass_query(settings)
    if raw.get("query") != query or raw["data"].get("remark"):
        raise ValueError("Cache Overpass incompatible avec la requête des zones pilotes")
    villages = normalize_villages(raw["data"], settings)
    if villages.empty:
        raise ValueError("Aucune localité dans le cache Overpass")
    write_geojson(destination, villages)
    cache_date = datetime.fromtimestamp(cache.stat().st_mtime, tz=timezone.utc).isoformat()
    manifest = {
        "dataset": "bargou_2026_historical_villages",
        "source": settings["alert"]["overpass"],
        "query": query, "query_buffer_m": settings["alert"]["distance_threshold_m"],
        "pilot_bounds": {key: list(zone.bounds) for key, zone in zone_shapes(settings).items()},
        "osm_base_utc": raw["data"]["osm3s"]["timestamp_osm_base"],
        "cache_recorded_utc": cache_date,
        "retrieval_date_utc": cache_date[:10],
        "retrieval_date_basis": "OSM base timestamp and local cache write date",
        "raw_cache_sha256": file_sha256(cache),
        "sha256": file_sha256(destination),
        "features": len(villages),
        "zones": dict(sorted(Counter(villages.zone).items())),
        "osm_types": dict(sorted(Counter(villages.osm_type).items())),
        "crs": "EPSG:4326",
        "license": "ODbL-1.0",
        "attribution": OSM_SOURCE,
        "license_url": "https://www.openstreetmap.org/copyright",
    }
    write_json(manifest_path, manifest)
    return manifest


def load_frozen(settings: dict, path: Path | None = None) -> tuple[gpd.GeoDataFrame, dict]:
    path = SNAPSHOT if path is None else path
    manifest = json.loads(path.with_suffix(".manifest.json").read_text(encoding="utf-8"))
    if file_sha256(path) != manifest["sha256"]:
        raise ValueError("Empreinte du jeu historique OSM incohérente")
    zones = zone_shapes(settings)
    if {key: list(zone.bounds) for key, zone in zones.items()} != manifest["pilot_bounds"]:
        raise ValueError("Les zones pilotes ne correspondent pas au jeu historique OSM")
    frame = gpd.read_file(path)
    point_layer(frame)
    if (frame.crs.to_epsg() != 4326 or not set(COLUMNS) <= set(frame.columns)
            or frame.village_id.isna().any() or not frame.village_id.is_unique
            or len(frame) != manifest["features"] or dict(Counter(frame.zone)) != manifest["zones"]
            or dict(Counter(frame.osm_type)) != manifest["osm_types"]
            or any(zone not in zones.index or not zones[zone].covers(point)
                   for zone, point in zip(frame.zone, frame.geometry, strict=True))):
        raise ValueError("Schéma ou emprise du jeu historique OSM incohérents")
    return frame, manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("destination", type=Path)
    options = parser.parse_args()
    print(json.dumps(freeze(load_settings(), options.cache, options.destination), ensure_ascii=False))
