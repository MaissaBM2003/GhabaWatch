from affine import Affine
import numpy as np
import pytest
from rasterio.crs import CRS

from scripts.classify_severity import classify, polygons, statistics
from scripts.preprocess import Grid


def test_severity_boundaries_and_areas(settings):
    cfg = settings["severity"]
    values = np.array([[-0.11, -0.10, 0.10, 0.27, 0.44, 0.66, np.nan]], dtype="float32")
    classes = classify(values, cfg["thresholds"])
    assert classes.tolist() == [[1, 2, 3, 4, 5, 6, 0]]
    grid = Grid(CRS.from_epsg(32632), Affine(20, 3, 550000, 2, -20, 4000000), *classes.shape)
    expected = 406 / 10000
    assert grid.pixel_hectares == pytest.approx(expected)
    assert statistics(classes, grid, cfg).area_ha.sum() == pytest.approx(6 * expected)
    geoms = polygons(classes, grid, cfg, {"event_id": "fixture"})
    assert geoms.crs.to_epsg() == 4326 and geoms.is_valid.all() and len(geoms) == 6
    assert geoms.area_ha.sum() == pytest.approx(6 * expected)
