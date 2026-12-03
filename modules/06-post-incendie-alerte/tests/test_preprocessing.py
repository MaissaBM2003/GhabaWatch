import json

from affine import Affine
import numpy as np
import rasterio
from rasterio.crs import CRS

from scripts.preprocess import Grid, find_acquisition, preprocess, write_raster


def make_scene(root, phase, date, *, cloudy=True):
    directory = root / phase
    directory.mkdir(parents=True)
    grid = Grid(CRS.from_epsg(32632), Affine(20, 0, 558000, 0, -20, 3993000), 8, 8)
    bands = {"B8A": np.full(grid.shape, 5000 if phase == "before" else 3500, dtype="uint16"),
             "B12": np.full(grid.shape, 2000 if phase == "before" else 4000, dtype="uint16"),
             "SCL": np.full(grid.shape, 4, dtype="uint8")}
    if cloudy:
        bands["SCL"][2, 2] = 9
        bands["SCL"][2, 3] = 6
        bands["B8A"][4, 4] = 0
    for name, values in bands.items():
        write_raster(directory / f"{name}.tif", values, grid, 0)
    (directory / "acquisition.json").write_text(json.dumps(
        {"product_id": f"fixture-{phase}", "acquisition_utc": date, "source": "synthetic_test",
         "units": "dn", "quantification": 10000, "offsets": {"B8A": -1000, "B12": -1000},
         "bands": {name: name + ".tif" for name in bands}}), encoding="utf-8")
    return directory, grid


def test_calibration_and_scl(tmp_path, settings):
    path, grid = make_scene(tmp_path, "before", "2026-08-26T10:00:00Z")
    scene = find_acquisition(path, settings["sentinel2"])
    result = preprocess(scene, grid, np.ones(grid.shape, dtype=bool), settings["sentinel2"])
    np.testing.assert_allclose(result["B8A"][0, 0], 0.4)
    for index in [(2, 2), (2, 3), (4, 4)]:
        assert np.isnan(result["B8A"][index])


def test_reflectance_avoids_second_offset(tmp_path, settings):
    path, grid = make_scene(tmp_path, "before", "2026-08-26T10:00:00Z", cloudy=False)
    manifest = path / "acquisition.json"
    metadata = json.loads(manifest.read_text())
    metadata["units"] = "reflectance"
    manifest.write_text(json.dumps(metadata))
    for name, value in (("B8A", 0.4), ("B12", 0.1)):
        write_raster(path / f"{name}.tif", np.full(grid.shape, value, dtype="float32"), grid, np.nan)
    scene = find_acquisition(path, settings["sentinel2"])
    result = preprocess(scene, grid, np.ones(grid.shape, dtype=bool), settings["sentinel2"])
    np.testing.assert_allclose(result["B8A"], 0.4)


def test_safe_directory_metadata(tmp_path, settings):
    directory = tmp_path / "S2A_MSIL2A_EXAMPLE.SAFE"
    bands = directory / "GRANULE/x/IMG_DATA/R20m"
    bands.mkdir(parents=True)
    for band in ("B8A", "B12", "SCL"):
        (bands / f"tile_{band}_20m.jp2").touch()
    metadata = directory / "MTD_MSIL2A.xml"
    metadata.write_text("""<Product><PROCESSING_BASELINE>05.11</PROCESSING_BASELINE>
    <PRODUCT_START_TIME>2026-08-21T10:00:00Z</PRODUCT_START_TIME>
    <BOA_QUANTIFICATION_VALUE>10000</BOA_QUANTIFICATION_VALUE>
    <BOA_ADD_OFFSET band_id="8">-1000</BOA_ADD_OFFSET>
    <BOA_ADD_OFFSET band_id="12">-900</BOA_ADD_OFFSET></Product>""")
    scene = find_acquisition(tmp_path, settings["sentinel2"])
    assert scene.offsets == {"B8A": -1000, "B12": -900}
    assert scene.bands["B12"].suffix == ".jp2"
