"""Build and verify the event analysis AOI shared by the CLI and notebooks."""
from hashlib import sha256
import json
import math
from pathlib import Path

import geopandas as gpd
from pyproj import CRS
from shapely import normalize, to_wkb
from shapely.geometry import mapping, shape

from .config import data_dir, file_sha256, path_within, write_json, zone_shapes

EVENT_METADATA = "processed/bargou_event_metadata.json"


def parameters(settings: dict) -> dict:
    event = settings["event"]
    zone = settings["areas"][event["zone"]]
    return {
        "algorithm": "projected_convex_hull_buffer_v1",
        "event_id": event["id"],
        "selection": {"zone": event["zone"], "dates_inclusive": event["dates"],
                      "firms_archive_dates_inclusive": settings["firms"]["dates"],
                      "type": event["type"], "confidence": "all"},
        "input_crs": "EPSG:4326",
        "processing_crs": settings["crs"]["metric"],
        "output_crs": "EPSG:4326",
        "buffer_m": event["aoi_buffer_m"],
        "clip": "intersection_with_configured_pilot_rectangle",
        "pilot_bbox_lonlat": [zone[key] for key in ("west", "south", "east", "north")],
        "fingerprint_method": "sha256_normalized_wkb_2d_little_endian",
    }


def canonical_aoi(fires, settings: dict):
    """Buffer the selected hotspot hull in metres and clip it to the configured pilot."""
    spec = parameters(settings)
    metric = CRS.from_user_input(spec["processing_crs"])
    buffer = spec["buffer_m"]
    west, south, east, north = spec["pilot_bbox_lonlat"]
    if not (metric.is_projected and all(a.unit_conversion_factor == 1 for a in metric.axis_info)
            and math.isfinite(buffer) and buffer > 0 and west < east and south < north):
        raise ValueError("AOI : projection en mètres, tampon positif et emprise valide requis")
    if fires.empty or not (fires.longitude.between(west, east).all() and
                           fires.latitude.between(south, north).all()):
        raise ValueError("AOI : aucune détection ou coordonnées hors de la zone de l’événement")
    points = gpd.GeoSeries(gpd.points_from_xy(fires.longitude, fires.latitude), crs=4326)
    zone = zone_shapes(settings).to_crs(metric)[settings["event"]["zone"]]
    polygon = points.to_crs(metric).union_all().convex_hull.buffer(buffer).intersection(zone)
    aoi = gpd.GeoSeries([polygon], crs=metric).to_crs(4326)[0]
    geometry_fingerprint(aoi)
    return aoi


def geometry_fingerprint(geometry) -> str:
    if (geometry.geom_type not in {"Polygon", "MultiPolygon"} or geometry.is_empty
            or geometry.has_z or not geometry.is_valid):
        raise ValueError("AOI : géométrie polygonale WGS84 invalide")
    west, south, east, north = geometry.bounds
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("AOI : bornes géographiques invalides")
    return sha256(to_wkb(normalize(geometry), output_dimension=2, byte_order=1)).hexdigest()


def _paths(settings: dict) -> tuple[Path, Path]:
    root = data_dir(settings)
    return path_within(root, settings["paths"]["aoi"]), path_within(root, EVENT_METADATA)


def _read_geometry(path: Path, event_id: str):
    document = json.loads(path.read_text(encoding="utf-8"))
    features = document.get("features", [])
    if document.get("type") != "FeatureCollection" or document.get("crs") or len(features) != 1:
        raise ValueError("AOI : une seule entité GeoJSON RFC 7946 attendue")
    feature = features[0]
    if feature.get("properties", {}).get("event_id") != event_id:
        raise ValueError("AOI : événement inattendu")
    return shape(feature["geometry"])


def _checksums(settings: dict) -> dict[str, str]:
    raw = data_dir(settings) / "raw/firms"
    return {name: file_sha256(path_within(raw, name)) for name in settings["firms"]["files"].values()}


def persist_aoi(settings: dict, geometry, metadata: dict, *, regenerate: bool = False) -> dict:
    """Write provenance for the canonical geometry, guarding against accidental replacement."""
    path, record = _paths(settings)
    spec = parameters(settings)
    fingerprint = geometry_fingerprint(geometry)
    archive_hashes = {item["fichier"]: item["sha256"] for item in metadata["input_files"]}
    if metadata["event_id"] != spec["event_id"] or archive_hashes != _checksums(settings):
        raise ValueError("AOI : événement ou empreintes des entrées FIRMS incohérents")
    if not regenerate and (path.exists() or record.exists()):
        try:
            previous = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
            if "aoi" in previous:
                _, provenance = verify_aoi(settings)
                existing = provenance["geometry_sha256"]
            else:
                # The legacy output can be migrated only if the geometry is already canonical.
                existing = geometry_fingerprint(_read_geometry(path, spec["event_id"]))
            if existing != fingerprint:
                raise ValueError("géométrie différente du recalcul")
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise ValueError(
                "AOI existante incompatible. Préserver les anciens résultats et utiliser un "
                "nouvel espace ou --regenerate-aoi pour une révision volontaire."
            ) from error
    write_json(path, {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"event_id": spec["event_id"],
                                          "purpose": "Zone de recherche Sentinel-2"},
         "geometry": mapping(normalize(geometry))}
    ]})
    area = gpd.GeoSeries([geometry], crs=4326).to_crs(spec["processing_crs"]).area.iloc[0]
    provenance = spec | {"geometry_type": geometry.geom_type, "area_ha": float(area / 10000),
                         "bbox_lonlat": list(geometry.bounds), "input_csv_sha256": archive_hashes,
                         "geometry_sha256": fingerprint, "geojson_sha256": file_sha256(path)}
    return provenance


def verify_aoi(settings: dict):
    """Validate the saved file, event, geometry, selection and source digests before analysis."""
    path, record = _paths(settings)
    spec = parameters(settings)
    try:
        metadata = json.loads(record.read_text(encoding="utf-8"))
        provenance = metadata["aoi"]
        geometry = _read_geometry(path, spec["event_id"])
        area_ha = gpd.GeoSeries([geometry], crs=4326).to_crs(spec["processing_crs"]).area.iloc[0] / 10000
        if (metadata["event_id"] != spec["event_id"]
                or any(provenance.get(key) != value for key, value in spec.items())
                or provenance["geometry_sha256"] != geometry_fingerprint(geometry)
                or provenance["geojson_sha256"] != file_sha256(path)
                or provenance["input_csv_sha256"] != _checksums(settings)
                or provenance["geometry_type"] != geometry.geom_type
                or not math.isclose(provenance["area_ha"], area_ha, rel_tol=0, abs_tol=1e-8)
                or provenance["bbox_lonlat"] != list(geometry.bounds)):
            raise ValueError("événement, géométrie, réglages ou archives divergents")
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ValueError("AOI canonique ou provenance incompatible. Lancer scripts.explore_firms "
                         "dans un espace propre ou régénérer explicitement l’emprise.") from error
    return geometry, provenance


def load_aoi(settings: dict):
    return verify_aoi(settings)[0]
