"""Classify dNBR and vectorize polygons with pixel-derived areas."""
import geopandas as gpd
import numpy as np
import pandas as pd
from rasterio.features import shapes
from shapely import make_valid
from shapely.geometry import MultiPolygon, shape

from .preprocess import Grid


def classify(data: np.ndarray, thresholds: list[float]) -> np.ndarray:
    levels = np.asarray(thresholds, dtype=np.result_type(data.dtype, np.float32))
    if (len(levels) != 5 or not np.isfinite(levels).all() or not (np.diff(levels) > 0).all()):
        raise ValueError("Cinq seuils de sévérité croissants sont requis")
    valid = np.isfinite(data)
    classes = np.zeros(data.shape, dtype="uint8")
    classes[valid] = np.searchsorted(levels, data[valid], side="right") + 1
    return classes


def class_definition(code: int, settings: dict) -> dict:
    thresholds = [None, *settings["thresholds"], None]
    return dict(severity_code=code, severity_class=settings["labels"][code - 1],
                dnbr_min=thresholds[code - 1], dnbr_max=thresholds[code])


def statistics(classes: np.ndarray, grid: Grid, settings: dict) -> pd.DataFrame:
    if classes.shape != grid.shape:
        raise ValueError("Dimensions de sévérité incompatibles")
    return pd.DataFrame([
        class_definition(code, settings) | {"pixel_count": count, "area_ha": count * grid.pixel_hectares}
        for code in range(1, 7) for count in [int(np.count_nonzero(classes == code))]
    ])


def polygons(classes: np.ndarray, grid: Grid, settings: dict, event: dict) -> gpd.GeoDataFrame:
    rows = []
    for coords, code in shapes(classes, mask=classes > 0, transform=grid.transform, connectivity=4):
        geom = make_valid(shape(coords))
        if geom.geom_type == "GeometryCollection":
            parts = [p for g in geom.geoms for p in
                     ([g] if g.geom_type == "Polygon" else getattr(g, "geoms", []))
                     if p.geom_type == "Polygon"]
            geom = MultiPolygon(parts)
        if not geom.is_empty:
            pixels = round(geom.area / (grid.pixel_hectares * 10000))
            rows.append(class_definition(int(code), settings) | event | {
                "area_ha": pixels * grid.pixel_hectares, "pixel_count": pixels, "geometry": geom})
    return gpd.GeoDataFrame(rows, geometry="geometry" if rows else [], crs=grid.crs).to_crs(4326)
