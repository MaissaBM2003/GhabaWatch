"""Données synthétiques uniquement : preuves techniques, aucune métrique scientifique."""
import copy
import json

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Point

from risque_ia.common import FEATURES, load_config, read_json, write_json
from risque_ia.dataset import build_dataset, partitions, weather_features
from risque_ia.export import classify, export_date, validate_geojson
from risque_ia.grid import make_grid, save_grid, zone_polygon
from risque_ia.model import evaluate, train, test_final as run_final_test
from risque_ia.sources import DAILY, forest_cover, import_firms, normalize_firms, prepare_firms


@pytest.fixture
def cfg(tmp_path):
    conf = load_config()
    conf.update(data_dir=tmp_path / "data", output_dir=tmp_path / "outputs", n_estimators=8,
                season_months=[6], export_date="2026-06-15",
                zones={"a": [8.80, 36.77, 8.82, 36.79], "b": [9.60, 36.07, 9.62, 36.09]},
                weather_points={"a": [8.81, 36.78], "b": [9.61, 36.08]})
    conf["data_dir"].mkdir()
    conf["output_dir"].mkdir()
    return conf


def test_real_grid_dimensions_ids_bounds():
    conf = load_config()
    grid = make_grid(conf["zones"])
    assert grid.cell_id.is_unique
    assert len(grid) == 3146
    assert np.allclose(grid.loc[~grid.edge_cell, "area_m2"], 1_000_000, atol=0.01)
    for geom in grid.loc[~grid.edge_cell, "geometry"]:
        w, s, e, n = geom.bounds
        assert e - w == pytest.approx(1000)
        assert n - s == pytest.approx(1000)
    for zone, group in grid.groupby("zone"):
        assert group.geometry.union_all().symmetric_difference(zone_polygon(conf["zones"][zone])).area < 0.01
    assert grid.cell_id.tolist() == make_grid(dict(reversed(list(conf["zones"].items())))).cell_id.tolist()
    assert grid.to_crs(4326).geometry.is_valid.all()


def make_weather(conf):
    dates = pd.date_range("2021-10-01", "2026-10-31")
    frames = []
    for zone in conf["zones"]:
        frames.append(pd.DataFrame({"zone": zone, "date": dates,
            "temperature_2m_max": 25 + dates.day.to_numpy() / 2,
            "relative_humidity_2m_mean": 60 - dates.day.to_numpy(),
            "wind_speed_10m_max": 10 + dates.day.to_numpy(),
            "precipitation_sum": np.where(dates.day.to_numpy() % 8 == 0, 4.0, 0.0)}))
    return pd.concat(frames, ignore_index=True)


def test_temporal_shift_and_missing_rain(cfg):
    weather = make_weather(cfg)
    before = weather_features(weather, cfg)
    altered = weather.copy()
    altered.loc[altered.date.ge("2026-06-15"), DAILY] = 999
    after = weather_features(altered, cfg)
    cols = FEATURES[1:]
    pd.testing.assert_frame_equal(before.loc[before.date_cible.eq("2026-06-15"), cols], after.loc[after.date_cible.eq("2026-06-15"), cols])
    row = before[(before.zone == "a") & before.date_cible.eq("2026-06-15")].iloc[0]
    assert row.date_information == pd.Timestamp("2026-06-14")
    assert row.temperature_2m_max == 32
    assert row.rain_7d == 4
    assert row.dry_days == 6
    broken = weather[~((weather.zone == "a") & weather.date.eq("2026-06-12"))]
    missing = weather_features(broken, cfg)
    assert np.isnan(missing[(missing.zone == "a") & missing.date_cible.eq("2026-06-15")].iloc[0].dry_days)


def firms_frame(cfg, grid):
    points = grid.to_crs(4326)
    rows = []
    for year in range(2022, 2027):
        for zone in cfg["zones"]:
            geom = points[points.zone.eq(zone)].iloc[0].geometry.representative_point()
            for day in [5, 10, 15, 20, 25]:
                rows.append({"latitude": geom.y, "longitude": geom.x, "acq_date": f"{year}-06-{day:02}",
                             "acq_time": "1100", "satellite": "N20", "instrument": "VIIRS",
                             "confidence": "n", "version": "1.0", "type": 0})
    return pd.DataFrame(rows)


def test_firms_timezone_confidence_duplicates_and_sensor(cfg):
    frame = pd.DataFrame([{"latitude": 36.8, "longitude": 8.8, "acq_date": "2025-06-01", "acq_time": "2330",
                           "satellite": "N20", "instrument": "VIIRS", "confidence": "n", "version": "1.0"}])
    normalized = normalize_firms(pd.concat([frame, frame]), cfg)
    assert len(normalized) == 1
    assert normalized.iloc[0].date_cible == "2025-06-02"
    assert normalize_firms(frame.assign(confidence="l"), cfg).empty
    with pytest.raises(ValueError, match="satellite"):
        normalize_firms(frame.assign(satellite="N21"), cfg)
    with pytest.raises(ValueError, match="NRT"):
        normalize_firms(frame.assign(version="2.0NRT"), cfg)


def test_split_guards(cfg):
    rows = pd.DataFrame({"year": [2022, 2024, 2025, 2026], "date_cible": ["2022-06-01", "2024-06-01", "2025-06-01", "2026-06-01"]})
    splits = partitions(rows, cfg)
    assert set(splits["train"].year) == {2022, 2024}
    assert set(splits["validation"].year) == {2025}
    assert set(splits["test"].year) == {2026}
    with pytest.raises(ValueError, match="sans données"):
        partitions(rows[rows.year != 2025], cfg)


def test_undefined_metrics_and_classes():
    metrics = evaluate([0, 0], [0.1, 0.2], 0.5)
    assert metrics["recall"] is None
    assert metrics["precision"] is None
    assert metrics["average_precision"] is None
    assert metrics["f1"] is None
    assert metrics["confusion_matrix"] == [[2, 0], [0, 0]]
    assert classify([0, 0.2, 0.4, 0.6, 0.8, 1], [0.2, 0.4, 0.6, 0.8]).tolist() == [0, 1, 2, 3, 4, 4]


def test_synthetic_end_to_end_missing_day_and_export(cfg, tmp_path):
    grid = save_grid(cfg)
    grid["tree_fraction"] = np.linspace(0.3, 0.9, len(grid))
    grid.to_crs(4326).to_file(cfg["data_dir"] / "processed" / "GW_IA_MaillesBoisees.geojson", driver="GeoJSON")
    make_weather(cfg).to_csv(cfg["data_dir"] / "processed" / "weather.csv", index=False)
    csv = tmp_path / "SYNTHETIC_firms.csv"
    firms_frame(cfg, grid).to_csv(csv, index=False)
    gaps = tmp_path / "gaps.json"
    write_json(gaps, ["2025-06-07"])
    for zone in cfg["zones"]:
        import_firms(cfg, csv, zone, "2021-12-31", "2026-10-31", "SYNTHETIC_TEST_ONLY", gaps)
    prepare_firms(cfg)
    coverage = pd.read_csv(cfg["data_dir"] / "processed" / "firms_coverage.csv")
    assert "2025-06-07" not in coverage.date_cible.values
    assert "2021-12-31" not in coverage.date_cible.values  # Premier jour local incomplet.
    rows = build_dataset(cfg)
    assert "2025-06-07" not in rows.date_cible.values
    assert rows.target.sum() == 50
    full_dataset = pd.read_csv(cfg["data_dir"] / "processed" / "dataset.csv.gz")
    full_dataset[full_dataset.year.ne(2026)].to_csv(cfg["data_dir"] / "processed" / "dataset.csv.gz", index=False)
    train(cfg)
    with pytest.raises(ValueError, match="Aucun jour test"):
        run_final_test(cfg)
    full_dataset.to_csv(cfg["data_dir"] / "processed" / "dataset.csv.gz", index=False)
    validation_before = (cfg["output_dir"] / "validation.json").read_bytes()
    run_final_test(cfg)
    assert (cfg["output_dir"] / "validation.json").read_bytes() == validation_before
    export_date(cfg)
    path = cfg["output_dir"] / "GW_IA_RisqueFeu.geojson"
    assert validate_geojson(path, len(grid)) == len(grid)
    assert (cfg["output_dir"] / "GW_IA_RisqueFeu.png").stat().st_size > 10000
    assert len(read_json(cfg["output_dir"] / "GW_IA_Observations.geojson")["features"]) == 2
    scores_before = [f["properties"]["score_rf"] for f in read_json(path)["features"]]
    # Supprimer les observations après coup ne peut pas changer les prédictions.
    detections = pd.read_csv(cfg["data_dir"] / "processed" / "firms_detections.csv")
    detections.iloc[:0].to_csv(cfg["data_dir"] / "processed" / "firms_detections.csv", index=False)
    export_date(cfg)
    assert scores_before == [f["properties"]["score_rf"] for f in read_json(path)["features"]]
    assert read_json(cfg["output_dir"] / "validation.json")["test_used_for_selection"] is False


def test_forest_fraction_on_synthetic_raster(cfg):
    import rasterio
    from rasterio.transform import from_origin
    grid = save_grid(cfg)
    folder = cfg["data_dir"] / "raw" / "worldcover"
    folder.mkdir(parents=True)
    for zone in cfg["zones"]:
        w, s, e, n = grid[grid.zone.eq(zone)].total_bounds
        width, height = int(np.ceil((e - w) / 10)) + 2, int(np.ceil((n - s) / 10)) + 2
        with rasterio.open(folder / f"{zone}_utm10m.tif", "w", driver="GTiff", crs=32632,
                           transform=from_origin(w - 10, n + 10, 10, 10), width=width, height=height,
                           count=1, dtype="uint8", nodata=0) as dst:
            dst.write(np.full((height, width), 10, dtype="uint8"), 1)
    forest_cover(cfg)
    selected = gpd.read_file(cfg["data_dir"] / "processed" / "GW_IA_MaillesBoisees.geojson")
    assert len(selected) == len(grid)
    assert np.allclose(selected.tree_fraction, 1)


def test_geojson_rejects_bad_score(tmp_path):
    path = tmp_path / "bad.geojson"
    write_json(path, {"type": "FeatureCollection", "features": []})
    with pytest.raises(ValueError, match="vide"):
        validate_geojson(path)
    write_json(path, {"type": "FeatureCollection", "features": [{"type": "Feature",
        "geometry": {"type": "Polygon", "coordinates": [[[9,36],[9.01,36],[9.01,36.01],[9,36.01],[9,36]]]},
        "properties": {"cell_id": "a", "zone": "a", "date_cible": "2026-06-15", "pct_arbore": 80,
                       "score_rf": 1.5, "indice_risque": 100, "classe_risque": "extrême"}}]})
    with pytest.raises(ValueError, match="Bornes"):
        validate_geojson(path)


def test_empty_firms_csv_and_fully_missing_period(cfg, tmp_path):
    grid = save_grid(cfg)
    csv = tmp_path / "SYNTHETIC_empty.csv"
    firms_frame(cfg, grid).iloc[:0].to_csv(csv, index=False)
    import_firms(cfg, csv, "a", "2026-06-01", "2026-06-03", "SYNTHETIC_TEST_ONLY")
    prepare_firms(cfg)
    coverage = pd.read_csv(cfg["data_dir"] / "processed" / "firms_coverage.csv")
    assert coverage.date_cible.tolist() == ["2026-06-02", "2026-06-03"]
    assert pd.read_csv(cfg["data_dir"] / "processed" / "firms_detections.csv").empty
    gaps = tmp_path / "gaps.json"
    write_json(gaps, ["2026-06-02", "2026-06-03"])
    import_firms(cfg, csv, "a", "2026-06-01", "2026-06-03", "SYNTHETIC_TEST_ONLY", gaps)
    prepare_firms(cfg)
    assert pd.read_csv(cfg["data_dir"] / "processed" / "firms_coverage.csv").empty
