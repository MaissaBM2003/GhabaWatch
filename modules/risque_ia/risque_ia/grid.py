from __future__ import annotations

import math
import geopandas as gpd
import numpy as np
from pyproj import Transformer
from shapely.geometry import Polygon, box
from shapely.ops import transform


def zone_polygon(bounds):
    """Densifier les limites WGS84 avant projection (erreur sous-centimétrique)."""
    w, s, e, n = bounds
    points = []
    for a, b in [((w, s), (e, s)), ((e, s), (e, n)), ((e, n), (w, n)), ((w, n), (w, s))]:
        points.extend(zip(np.linspace(a[0], b[0], 101), np.linspace(a[1], b[1], 101)))
    return transform(Transformer.from_crs(4326, 32632, always_xy=True).transform, Polygon(points))


def make_grid(zones):
    rows = []
    for zone, bounds in zones.items():
        footprint = zone_polygon(bounds)
        xmin, ymin, xmax, ymax = footprint.bounds
        for x in range(math.floor(xmin / 1000), math.ceil(xmax / 1000)):
            for y in range(math.floor(ymin / 1000), math.ceil(ymax / 1000)):
                square = box(x * 1000, y * 1000, (x + 1) * 1000, (y + 1) * 1000)
                geom = square.intersection(footprint)
                if geom.area > 0.01:
                    rows.append({"cell_id": f"{zone}_32N_{x}_{y}", "zone": zone,
                                 "edge_cell": geom.area < 999999.99,
                                 "area_m2": geom.area, "geometry": geom})
    return gpd.GeoDataFrame(rows, crs=32632).sort_values("cell_id").reset_index(drop=True)


def save_grid(cfg):
    grid = make_grid(cfg["zones"])
    path = cfg["data_dir"] / "processed" / "GW_IA_Grille.geojson"
    path.parent.mkdir(parents=True, exist_ok=True)
    grid.to_crs(4326).to_file(path, driver="GeoJSON")
    print(grid.groupby("zone").agg(mailles=("cell_id", "size"), bords=("edge_cell", "sum")).to_string())
    return grid


def load_grid(cfg, forest=False):
    name = "GW_IA_MaillesBoisees.geojson" if forest else "GW_IA_Grille.geojson"
    return gpd.read_file(cfg["data_dir"] / "processed" / name).to_crs(32632)
