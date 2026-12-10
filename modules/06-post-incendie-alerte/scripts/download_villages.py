"""Acquire OSM village and hamlet representative points with a local fallback."""
import argparse
from datetime import datetime, timezone
import json
import logging
import math
import os
from pathlib import Path

import geopandas as gpd
from shapely import make_valid
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.ops import polygonize, unary_union

from .config import data_dir, get_json, http_session, load_settings, write_geojson, write_json, zone_shapes

OSM_SOURCE = "© OpenStreetMap contributors (ODbL)"
COLUMNS = ["village_id", "name", "osm_type", "osm_id", "latitude", "longitude", "zone", "source"]


def overpass_query(settings: dict) -> str:
    bounds = [(s, w, n, e) for w, s, e, n in
              (zone.bounds for zone in zone_shapes(settings, settings["alert"]["distance_threshold_m"]))]
    clauses = "".join(f'nwr["place"~"^(village|hamlet)$"]({s},{w},{n},{e});' for s, w, n, e in bounds)
    return f"[out:json][timeout:45];({clauses});out geom;"


def overpass_geometry(element: dict):
    def ring(vertices):
        return [(p["lon"], p["lat"]) for p in vertices]

    if element["type"] == "node":
        return Point(element["lon"], element["lat"])
    if element["type"] == "way":
        coords = ring(element["geometry"])
        return Polygon(coords) if len(coords) >= 4 and coords[0] == coords[-1] else None
    outers, inners = [], []
    for member in element.get("members", []):
        if member["type"] == "way" and len(member.get("geometry", [])) >= 2:
            lines = inners if member["role"] == "inner" else outers
            lines.append(LineString(ring(member["geometry"])))
    if not outers:
        return None
    return unary_union(list(polygonize(unary_union(outers)))).difference(
        unary_union(list(polygonize(unary_union(inners)))))


def normalize_villages(raw: dict, settings: dict) -> gpd.GeoDataFrame:
    """Normalize either Overpass JSON or an Overpass Turbo GeoJSON export."""
    zones = zone_shapes(settings)
    rows, rejected = {}, 0
    elements = raw.get("elements", raw.get("features"))
    if not isinstance(elements, list):
        raise ValueError("Export OSM invalide : elements ou features attendu")
    for element in elements:
        try:
            if raw.get("type") == "FeatureCollection":
                tags = element["properties"]
                osm_type, osm_id = (tags.get("@id") or element["id"]).split("/", 1)
                geometry = shape(element["geometry"])
            else:
                tags = element.get("tags", {})
                osm_type, osm_id = element["type"], element["id"]
                geometry = overpass_geometry(element)
            if tags.get("place") not in {"village", "hamlet"}:
                continue
            osm_id = int(osm_id)
            if (osm_type not in {"node", "way", "relation"} or osm_id <= 0 or geometry is None
                    or geometry.is_empty or not all(map(math.isfinite, geometry.bounds))):
                raise ValueError("Objet OSM incomplet")
            west, south, east, north = geometry.bounds
            if not (-180 <= west <= east <= 180 and -90 <= south <= north <= 90):
                raise ValueError("Coordonnées OSM hors limites")
            point = make_valid(geometry).representative_point()
            if point.is_empty or not (-180 <= point.x <= 180 and -90 <= point.y <= 90):
                raise ValueError("Coordonnées OSM invalides")
        except (KeyError, ValueError, TypeError, AttributeError):
            rejected += 1
            continue
        zone = next((key for key, polygon in zones.items() if polygon.covers(point)), None)
        if zone is None:
            continue
        village_id = f"{osm_type}/{osm_id}"
        name = tags.get("name:fr") or tags.get("name") or f"Localité OSM {village_id}"
        rows[village_id] = {"village_id": village_id, "name": name, "osm_type": osm_type, "osm_id": osm_id,
                            "latitude": point.y, "longitude": point.x, "zone": zone, "source": OSM_SOURCE,
                            "geometry": point, "_identity": tags.get("wikidata")}
    if rejected:
        logging.warning("%d objets OSM incomplets ou invalides ignorés", rejected)
    retained, identities, points = [], set(), set()
    for row in sorted(rows.values(), key=lambda r: (r["osm_type"] != "node", r["village_id"])):
        identity = row.pop("_identity")
        point_key = (row["name"].casefold(), round(row["longitude"], 6), round(row["latitude"], 6))
        if (identity and identity in identities) or point_key in points:
            continue
        retained.append(row)
        points.add(point_key)
        if identity:
            identities.add(identity)
    return gpd.GeoDataFrame(retained, columns=[*COLUMNS, "geometry"], geometry="geometry", crs=4326)


def read_hosted_villages(item_id: str, settings: dict) -> gpd.GeoDataFrame:
    """Read the explicit Module 06 village item in ArcGIS Online Notebooks."""
    from arcgis.gis import GIS

    item = GIS("home").content.get(item_id)
    if item is None or item.type != "Feature Service" or len(item.layers) != 1:
        raise ValueError("Couche de villages ArcGIS inaccessible ou invalide")
    layer = item.layers[0]
    result = layer.query(where="1=1", out_fields=",".join(COLUMNS), out_sr=4326)
    if result.features and result.spatial_reference.get("wkid") != 4326:
        raise ValueError("La couche de villages ArcGIS doit renvoyer EPSG:4326")
    rows = []
    zones = zone_shapes(settings)
    for feature in result.features:
        attrs = feature.attributes
        point = Point(feature.geometry["x"], feature.geometry["y"])
        zone = attrs.get("zone")
        if zone not in zones.index or not zones[zone].covers(point):
            raise ValueError("Un village de la couche hébergée est hors des zones pilotes")
        rows.append({key: attrs[key] for key in COLUMNS} | {"geometry": point})
    villages = gpd.GeoDataFrame(rows, columns=[*COLUMNS, "geometry"], geometry="geometry", crs=4326)
    if villages.village_id.isna().any() or villages.village_id.duplicated().any():
        raise ValueError("Identifiants de villages hébergés manquants ou dupliqués")
    return villages


def load_villages(settings: dict, *, refresh: bool = False, local: Path | None = None,
                  publish_local: bool = True) -> gpd.GeoDataFrame:
    directory = data_dir(settings)
    cache = directory / "raw/osm/overpass_cache.json"
    manual = directory / settings["paths"]["villages_input"]
    query = overpass_query(settings)
    cfg = settings["alert"]
    now = datetime.now(timezone.utc).timestamp()
    if not refresh and local is None and (item_id := os.getenv("GW_ARCGIS_VILLAGES_ITEM_ID")):
        villages = read_hosted_villages(item_id, settings)
        write_geojson(directory / settings["paths"]["villages"], villages)
        return villages
    if local is not None:
        raw = json.loads(local.read_text(encoding="utf-8-sig"))
    elif not refresh and cache.exists() and (now - cache.stat().st_mtime) < cfg["village_cache_days"] * 86400:
        previous = json.loads(cache.read_text(encoding="utf-8"))
        if previous["query"] == query:
            raw = previous["data"]
        else:
            return load_villages(settings, refresh=True)
    elif manual.is_file() and not refresh:
        logging.info("Export OSM local (date de collecte non documentée) : %s", manual)
        raw = json.loads(manual.read_text(encoding="utf-8-sig"))
    else:
        with http_session() as session:
            raw = get_json(session, cfg["overpass"], data=query)
        if raw.get("remark") or "elements" not in raw:
            raise RuntimeError("Overpass : réponse incomplète. Réessayer ou importer un export Overpass Turbo.")
        write_json(cache, {"query": query, "data": raw})
    villages = normalize_villages(raw, settings)
    if publish_local:
        write_geojson(directory / settings["paths"]["villages"], villages)
    logging.info("Localités surveillées : %d", len(villages))
    return villages


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--refresh", action="store_true")
    modes.add_argument("--local", type=Path)
    modes.add_argument("--query", action="store_true", help="Affiche la requête Overpass Turbo")
    args = parser.parse_args()
    settings = load_settings()
    if args.query:
        print(overpass_query(settings))
    else:
        load_villages(settings, refresh=args.refresh, local=args.local)


if __name__ == "__main__":
    main()
