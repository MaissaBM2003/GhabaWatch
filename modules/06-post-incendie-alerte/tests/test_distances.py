import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from scripts.config import zone_shapes
from scripts.detect_nearby_fires import find_alerts
from scripts.run_alert_pipeline import synthetic


@pytest.mark.parametrize("distance,count", [(1500, 1), (1999, 1), (2000, 0), (2001, 0)])
def test_strict_threshold(distance, count, settings):
    fires, villages = synthetic(settings, distance)
    result = find_alerts(fires, villages, settings, "SYNTHETIC_TEST")
    assert len(result) == count
    if count:
        assert result.iloc[0].distance_m == pytest.approx(distance)


def test_all_nearby_and_duplicate(settings):
    fire, village = synthetic(settings)
    fires = gpd.GeoDataFrame(pd.concat([fire, fire]), crs=fire.crs)
    villages = gpd.GeoDataFrame(pd.concat([village, village.assign(village_id="synthetic/2")]), crs=village.crs)
    assert len(find_alerts(fires, villages, settings, "SYNTHETIC_TEST")) == 2


def test_empty_and_invalid_crs(settings):
    fires, villages = synthetic(settings)
    assert find_alerts(fires.iloc[:0], villages, settings, "SYNTHETIC_TEST").empty
    assert find_alerts(fires, villages.iloc[:0], settings, "SYNTHETIC_TEST").empty
    with pytest.raises(ValueError, match="CRS absent"):
        find_alerts(fires.set_crs(None, allow_override=True), villages, settings, "SYNTHETIC_TEST")


def test_cross_boundary(settings):
    fires, villages = synthetic(settings)
    zone = zone_shapes(settings).to_crs(villages.crs).iloc[0]
    boundary = zone.boundary.interpolate(0.5, normalized=True)
    inward = zone.centroid
    dx, dy = (inward.x - boundary.x) / 100, (inward.y - boundary.y) / 100
    villages.geometry = [Point(boundary.x + dx, boundary.y + dy)]
    fires.geometry = [Point(boundary.x - dx, boundary.y - dy)]
    assert zone.covers(villages.geometry.iloc[0]) and not zone.covers(fires.geometry.iloc[0])
    assert len(find_alerts(fires, villages, settings, "SYNTHETIC_TEST")) == 1


def test_confidence_default_and_opt_in_filter(settings):
    fire, village = synthetic(settings)
    fire["confidence"] = "low"
    assert len(find_alerts(fire, village, settings, "LIVE_DRY_RUN")) == 1
    settings["alert"]["confidence"] = ["high", "nominal"]
    assert find_alerts(fire, village, settings, "LIVE_DRY_RUN").empty
