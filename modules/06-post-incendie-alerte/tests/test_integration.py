import json
import os
from types import SimpleNamespace
from unittest.mock import Mock
import zipfile

import geopandas as gpd
import numpy as np
import pytest
import rasterio
from rasterio.warp import transform_bounds
from shapely.geometry import box, mapping

from scripts import download_sentinel2
from scripts.aoi import EVENT_METADATA, persist_aoi
from scripts.config import data_dir, file_sha256, http_session, write_geojson, write_json
from scripts.download_fires import fetch_live
from scripts.download_villages import load_villages, normalize_villages
from scripts.publish_arcgis import prepare, upsert
from scripts.run_burn_pipeline import run
from test_preprocessing import make_scene


def build_burn_fixture(root, settings):
    sentinel = root / settings["paths"]["sentinel2"]
    first, grid = make_scene(sentinel, "before", "2026-08-25T10:00:00Z")
    second, _ = make_scene(sentinel, "after", "2026-09-03T10:00:00Z")
    west, north = grid.transform.c, grid.transform.f
    east = west + grid.transform.a * grid.width
    south = north + grid.transform.e * grid.height
    aoi = box(*transform_bounds(grid.crs, "EPSG:4326", west, south, east, north))
    raw = root / "raw/firms"
    raw.mkdir(parents=True)
    inventory = []
    for name in settings["firms"]["files"].values():
        file = raw / name
        file.write_text("synthetic input artifact", encoding="utf-8")
        inventory.append({"fichier": name, "sha256": file_sha256(file)})
    metadata = {"event_id": settings["event"]["id"], "input_files": inventory}
    metadata["aoi"] = persist_aoi(settings, aoi, metadata)
    write_json(root / EVENT_METADATA, metadata)
    return first, second


def test_synthetic_burn_exports(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    first, second = build_burn_fixture(tmp_path, settings)
    out = tmp_path / "products"
    metadata = run(settings, first, second, out)
    assert metadata["before"]["source"] == "synthetic_test"
    with rasterio.open(out / "dnbr.tif") as raster:
        assert raster.crs.to_epsg() == 32632 and np.isnan(raster.nodata)
        assert np.nanmax(raster.read(1)) == pytest.approx(0.6 - (-0.5 / 5.5))
    geojson = gpd.read_file(out / "burn_severity.geojson")
    assert geojson.crs.to_epsg() == 4326 and geojson.is_valid.all()
    definition, records = prepare(settings, "Severity", out / "burn_severity.geojson")
    assert len(records) == len(geojson) and definition["spatialReference"]["wkid"] == 4326


def test_reject_insufficient_coverage(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    first, second = build_burn_fixture(tmp_path, settings)
    settings["sentinel2"]["min_valid_fraction"] = 1.0
    out = tmp_path / "products"
    with pytest.raises(ValueError, match="Paire rejetée"):
        run(settings, first, second, out)
    assert not json.loads((out / "preprocessing_quality.json").read_text())["accepted"]
    assert not (out / "dnbr.tif").exists()


def test_catalogue_rank_and_pagination(tmp_path, monkeypatch, settings):
    monkeypatch.setenv("GW_DATA_DIR", str(tmp_path))
    build_burn_fixture(tmp_path, settings)

    def item(product_id, day, tile, clouds, online=True):
        return {"Name": f"S2A_MSIL2A_2026_T{tile}_test.SAFE", "Id": product_id, "Online": online,
                "ContentDate": {"Start": day + "T10:00:00Z"}, "ContentLength": 150,
                "GeoFootprint": mapping(box(9, 35, 10, 37)), "Attributes": [{"Name": "cloudCover", "Value": clouds}]}

    def response(_, url, **params):
        if url.endswith("page2"):
            return {"value": [item("before2", "2026-08-24", "32SNE", 4)]}
        if "2026-08" in params["$filter"]:
            return {"value": [item("before1", "2026-08-25", "32SNF", 1)],
                    "@odata.nextLink": settings["sentinel2"]["catalogue"] + "/page2"}
        return {"value": [item("during", "2026-09-01", "32SNE", 0),
                          item("after1", "2026-09-03", "32SNE", 9)]}

    monkeypatch.setattr(download_sentinel2, "get_json", response)
    records = download_sentinel2.discover(settings, object())
    assert [r["product_id"] for r in records if r["preferred_pair"]] == ["before2", "after1"]
    assert not next(r for r in records if r["product_id"] == "during")["eligible_for_pair"]


def test_osm_duplicate_and_polygon(settings):
    features = [{"type": "Feature", "id": key, "geometry": mapping(geometry),
                 "properties": {"place": "village", "wikidata": "Q1", "name": "fixture"}}
                for key, geometry in [("way/1", box(9.61, 36.03, 9.62, 36.04)),
                                      ("node/1", box(9.61, 36.03, 9.62, 36.04).centroid)]]
    unnamed = {"type": "Feature", "id": "way/2", "geometry": mapping(box(9.62, 36.03, 9.63, 36.04)),
               "properties": {"place": "hamlet"}}
    villages = normalize_villages({"type": "FeatureCollection", "features": [*features, unnamed]}, settings)
    assert villages.village_id.tolist() == ["node/1", "way/2"]
    assert villages.geometry.geom_type.eq("Point").all() and "way/2" in villages.iloc[1]["name"]


def test_publication_excludes_synthetic(tmp_path, settings):
    from scripts.detect_nearby_fires import find_alerts
    from scripts.run_alert_pipeline import synthetic

    fires, villages = synthetic(settings)
    file = tmp_path / "alerts.geojson"
    write_geojson(file, find_alerts(fires, villages, settings, "SYNTHETIC_TEST"))
    with pytest.raises(ValueError, match="exclu"):
        prepare(settings, "Alerts", file, allow_replay=True)


def test_controlled_arcgis_updates():
    layer = Mock()
    layer.query.return_value.features = [SimpleNamespace(attributes={"OBJECTID": 19, "gw_key": "existing"})]
    layer.edit_features.return_value = {"addResults": [{"success": True}], "updateResults": [{"success": True}]}
    records = [{"attributes": {"gw_key": key}, "geometry": {"x": 9.5, "y": 36.1}}
               for key in ("existing", "new")]
    upsert(layer, records, snapshot=True)
    call = layer.edit_features.call_args.kwargs
    assert call["adds"] == [records[1]]
    assert call["updates"][0]["attributes"]["OBJECTID"] == 19
    assert call["rollback_on_failure"]
    with pytest.raises(ValueError, match="obsolètes"):
        upsert(layer, records[1:], snapshot=True)
    assert layer.edit_features.call_count == 1


def test_archive_checks_unsafe_paths_and_extracts_bands(tmp_path):
    path = tmp_path / "product.zip"
    name = "test.SAFE"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("../outside.xml", "unsafe")
    with pytest.raises(ValueError, match="non sûr"):
        download_sentinel2.extract_safe(path, tmp_path / "safe", name)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(f"{name}/MTD_MSIL2A.xml", "fixture metadata")
        for band in ("B8A", "B12", "SCL", "B11"):
            archive.writestr(f"{name}/GRANULE/x/IMG_DATA/R20m/tile_{band}_20m.jp2", band)
    destination = tmp_path / "safe"
    download_sentinel2.extract_safe(path, destination, name)
    assert len(list(destination.rglob("*.jp2"))) == 3
    assert (destination / name / "MTD_MSIL2A.xml").is_file()


@pytest.mark.live
@pytest.mark.skipif(os.getenv("GW_RUN_LIVE_TESTS") != "1", reason="Activation explicite nécessaire")
@pytest.mark.parametrize("service", ["catalogue", "osm", "viirs"])
def test_public_services(service, settings):
    if service == "catalogue":
        with http_session() as session:
            assert download_sentinel2.discover(settings, session)
    elif service == "osm":
        assert len(load_villages(settings, refresh=True)) > 0
    else:
        _, status = fetch_live(settings)
        assert status["status"] in {"ok", "ok_empty"}
