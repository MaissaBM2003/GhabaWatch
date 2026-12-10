"""Calibrate, cloud-mask, crop and align Sentinel-2 acquisitions."""
from dataclasses import dataclass
from datetime import datetime
import json
import math
from pathlib import Path
import re

from affine import Affine
from defusedxml import ElementTree as ET
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import Resampling, reproject, transform_geom
from rasterio.windows import Window, bounds as window_bounds

from .config import path_within


@dataclass(frozen=True)
class Grid:
    crs: CRS
    transform: Affine
    height: int
    width: int

    @property
    def shape(self) -> tuple[int, int]:
        return self.height, self.width

    @property
    def pixel_hectares(self) -> float:
        return abs(self.transform.determinant) / 10000


@dataclass(frozen=True)
class Acquisition:
    bands: dict[str, Path]
    metadata: dict
    scale: float
    offsets: dict[str, float]
    raw_dn: bool


def _one(paths: list[Path], name: str, directory: Path) -> Path:
    if len(paths) != 1:
        raise ValueError(f"{directory} : un seul {name} attendu, {len(paths)} trouvés")
    return paths[0]


def find_acquisition(directory: Path, cfg: dict) -> Acquisition:
    """Read either SAFE XML or a documented analytical-band manifest."""
    if not directory.is_dir():
        raise FileNotFoundError(f"Acquisition Sentinel-2 absente : {directory}")
    required = [cfg["nir_band"], cfg["swir_band"], "SCL"]
    manual = directory / "acquisition.json"
    if manual.exists():
        metadata = json.loads(manual.read_text(encoding="utf-8"))
        for key in ("product_id", "acquisition_utc", "source"):
            if not metadata.get(key):
                raise ValueError(f"{manual} : préciser {key}")
        stamp = datetime.fromisoformat(metadata["acquisition_utc"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError(f"{manual} : préciser le fuseau UTC de l’acquisition")
        paths = {band: path_within(directory, metadata["bands"][band]) for band in required}
        units = metadata.get("units")
        if units == "reflectance":
            return Acquisition(paths, metadata, 1, dict.fromkeys(required, 0), False)
        if units != "dn":
            raise ValueError(f"{manual} : units doit valoir dn ou reflectance")
        offset = {band: float(metadata["offsets"][band]) for band in required[:-1]}
        return Acquisition(paths, metadata, float(metadata["quantification"]), offset, True)

    xml = _one(list(directory.rglob("MTD_MSIL2A.xml")), "MTD_MSIL2A.xml", directory)
    product = xml.parent
    bands = {band: _one(list(product.rglob(f"*_{band}_20m.jp2")), band, product) for band in required}
    root = ET.parse(xml).getroot()

    def nodes(tag):
        return [node for node in root.iter() if node.tag.split("}")[-1] == tag]

    def value(tag):
        return next((node.text for node in nodes(tag)), None)

    baseline = value("PROCESSING_BASELINE")
    if baseline is None:
        match = re.search(r"_N(\d\d)(\d\d)_", product.name)
        baseline = ".".join(match.groups()) if match else None
    quant = value("BOA_QUANTIFICATION_VALUE")
    sensing = value("PRODUCT_START_TIME")
    if quant is None or baseline is None or sensing is None:
        raise ValueError(f"{xml} : calibration ou date d’acquisition manquante")
    offsets_by_id = {node.attrib["band_id"]: float(node.text) for node in nodes("BOA_ADD_OFFSET")}
    ids = {"B8A": "8", "B12": "12"}
    if float(baseline) >= 4 and any(ids[band] not in offsets_by_id for band in required[:-1]):
        raise ValueError(f"{xml} : offsets BOA requis depuis la baseline 04.00")
    offsets = {band: offsets_by_id.get(ids[band], 0) for band in required[:-1]}
    metadata = {"product_id": value("PRODUCT_URI") or product.name, "source": "Copernicus Sentinel-2 L2A SAFE",
                "acquisition_utc": sensing, "processing_baseline": baseline,
                "units": "dn", "quantification": float(quant), "offsets": offsets,
                "bands": {band: str(path) for band, path in bands.items()}}
    manifest = product / "ghabawatch_download.json"
    if manifest.exists():
        metadata["cdse"] = json.loads(manifest.read_text(encoding="utf-8"))
    return Acquisition(bands, metadata, float(quant), offsets, True)


def target_grid(aoi, metric_crs: str, resolution: float) -> tuple[Grid, np.ndarray]:
    if not math.isfinite(resolution) or resolution <= 0:
        raise ValueError("Resolution métrique invalide")
    crs = CRS.from_string(metric_crs)
    if not crs.is_projected or crs.linear_units != "metre":
        raise ValueError("Un CRS projeté en mètres est requis")
    zone = gpd.GeoSeries([aoi], crs=4326).to_crs(crs)[0]
    west, south, east, north = zone.bounds
    x, y = math.floor(west / resolution) * resolution, math.ceil(north / resolution) * resolution
    width, height = math.ceil((east - x) / resolution), math.ceil((y - south) / resolution)
    grid = Grid(crs, Affine(resolution, 0, x, 0, -resolution, y), height, width)
    area = geometry_mask([zone], out_shape=grid.shape, transform=grid.transform, invert=True)
    if not area.any():
        raise ValueError("Aucun centre de pixel dans l’AOI")
    return grid, area


def check_raster(source) -> None:
    transform = source.transform
    if (source.crs is None or source.count != 1 or not all(map(math.isfinite, tuple(transform)))
            or transform.determinant == 0 or not all(map(math.isfinite, source.bounds))
            or transform.is_identity or not all(v > 0 for v in source.res)):
        raise ValueError(f"Raster monobande non géoréférencé ou invalide : {source.name}")


def _resample(array: np.ndarray, transform: Affine, crs: CRS, grid: Grid, method, nodata) -> np.ndarray:
    aligned = np.full(grid.shape, nodata, dtype=array.dtype)
    reproject(array, aligned, src_transform=transform, src_crs=crs, src_nodata=nodata,
              dst_transform=grid.transform, dst_crs=grid.crs, dst_nodata=nodata, resampling=method)
    return aligned


def preprocess(acquisition: Acquisition, grid: Grid, area: np.ndarray, cfg: dict) -> dict:
    """Exclude SCL-invalid samples before continuous interpolation and again on the target."""
    if (not math.isfinite(acquisition.scale) or acquisition.scale <= 0
            or not all(map(math.isfinite, acquisition.offsets.values()))):
        raise ValueError("Calibration Sentinel-2 invalide")
    result = {}
    target_bounds = window_bounds(Window(0, 0, grid.width, grid.height), grid.transform)
    from shapely.geometry import box, mapping

    with rasterio.open(acquisition.bands["SCL"]) as scl:
        check_raster(scl)
        for band in (cfg["nir_band"], cfg["swir_band"]):
            with rasterio.open(acquisition.bands[band]) as raster:
                check_raster(raster)
                if acquisition.raw_dn and not np.issubdtype(np.dtype(raster.dtypes[0]), np.integer):
                    raise ValueError(f"{raster.name} : DN entiers attendus")
                target = transform_geom(grid.crs, raster.crs, mapping(box(*target_bounds)))
                try:
                    window = geometry_window(raster, [target], pad_x=3, pad_y=3)
                except rasterio.errors.WindowError as error:
                    raise ValueError(f"{raster.name} : aucune intersection avec l’AOI") from error
                native = Grid(raster.crs, raster.window_transform(window), int(window.height), int(window.width))
                mask = np.zeros(native.shape, dtype="uint8")
                reproject(rasterio.band(scl, 1), mask, dst_transform=native.transform, dst_crs=native.crs,
                          dst_nodata=0, resampling=Resampling.nearest)
                dn = raster.read(1, window=window, masked=True).astype("float32").filled(np.nan)
                valid = np.isfinite(dn) & np.isin(mask, cfg["scl_keep"])
                if acquisition.raw_dn:
                    valid &= dn > 0
                reflectance = (dn + acquisition.offsets[band]) / acquisition.scale
                reflectance[~valid] = np.nan
                aligned = _resample(reflectance, native.transform, native.crs, grid, Resampling.bilinear, np.nan)
                valid_target = _resample(valid.astype("uint8"), native.transform, native.crs, grid,
                                         Resampling.nearest, 0)
                aligned[~(area & valid_target.astype(bool))] = np.nan
                result[band] = aligned
    return result


def write_raster(path: Path, data: np.ndarray, grid: Grid, nodata) -> None:
    if data.shape != grid.shape:
        raise ValueError("Dimensions incompatibles avec la grille de sortie")
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", width=grid.width, height=grid.height, count=1,
                       crs=grid.crs, transform=grid.transform, dtype=data.dtype, nodata=nodata,
                       compress="deflate") as raster:
        raster.write(data, 1)
