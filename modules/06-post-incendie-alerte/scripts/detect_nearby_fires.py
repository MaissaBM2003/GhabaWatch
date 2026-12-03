"""Find every hotspot–village pair strictly inside the metric threshold."""
import math

import geopandas as gpd
import numpy as np
from pyproj import CRS

from .download_fires import stable_id

ALERT_COLUMNS = ["alert_id", "fire_id", "village_id", "village_name", "distance_m",
                 "fire_latitude", "fire_longitude", "detected_at_utc", "satellite",
                 "confidence", "frp", "zone", "processing_mode", "source"]


def point_layer(frame: gpd.GeoDataFrame) -> None:
    if frame.crs is None:
        raise ValueError("CRS absent de la couche de points")
    if not (frame.geom_type.eq("Point").all() and frame.geometry.is_valid.all()
            and not frame.geometry.is_empty.any()):
        raise ValueError("La couche doit contenir des points valides")
    geographic = frame.to_crs(4326)
    if not (geographic.geometry.x.between(-180, 180).all()
            and geographic.geometry.y.between(-90, 90).all()):
        raise ValueError("Coordonnées de points hors limites")


def find_alerts(fires: gpd.GeoDataFrame, villages: gpd.GeoDataFrame, settings: dict,
                mode: str) -> gpd.GeoDataFrame:
    point_layer(fires)
    point_layer(villages)
    cfg = settings["alert"]
    threshold = float(cfg["distance_threshold_m"])
    metric = CRS.from_user_input(settings["crs"]["metric"])
    if (not math.isfinite(threshold) or threshold <= 0 or not metric.is_projected
            or not all(axis.unit_conversion_factor == 1 for axis in metric.axis_info)):
        raise ValueError("Distance positive et CRS projeté en mètres requis")
    if fires.empty or villages.empty:
        return gpd.GeoDataFrame(columns=ALERT_COLUMNS, geometry=[], crs=4326)
    selected = fires[fires.confidence.isin(cfg["confidence"])].drop_duplicates("fire_id").reset_index(drop=True)
    village_rows = villages.drop_duplicates("village_id").reset_index(drop=True)
    fire_points = selected.to_crs(metric).geometry
    village_points = village_rows.to_crs(metric).geometry
    hit_fire, hit_village = village_points.sindex.query(fire_points, predicate="dwithin", distance=threshold)
    fire_geo = selected.to_crs(4326)
    rows = []
    namespace = "live" if mode.startswith("LIVE_") else mode
    for i, j in zip(hit_fire, hit_village):
        distance = fire_points.iloc[i].distance(village_points.iloc[j])
        if not distance < threshold:
            continue
        fire, village = fire_geo.iloc[i], village_rows.iloc[j]
        point = fire.geometry
        rows.append({
            "alert_id": stable_id(namespace, fire.fire_id, village.village_id),
            "fire_id": fire.fire_id, "village_id": village.village_id, "village_name": village["name"],
            "distance_m": distance, "fire_latitude": point.y, "fire_longitude": point.x,
            "detected_at_utc": fire.detected_at_utc, "satellite": fire.satellite,
            "confidence": fire.confidence, "frp": fire.frp if np.isfinite(fire.frp) else None,
            "zone": village.zone, "processing_mode": mode, "source": fire.source, "geometry": point,
        })
    return gpd.GeoDataFrame(sorted(rows, key=lambda row: row["alert_id"]),
                            columns=[*ALERT_COLUMNS, "geometry"], geometry="geometry", crs=4326)
