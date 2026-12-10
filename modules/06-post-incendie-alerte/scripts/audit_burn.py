"""Audit existing local burn products without modifying the scientific outputs."""

import argparse
from collections import Counter
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Geod
import rasterio
from rasterio.features import rasterize
from rasterio.warp import Resampling, reproject

from .aoi import verify_aoi
from .classify_severity import classify
from .compute_dnbr import nbr
from .config import data_dir, file_sha256, load_settings, output_dir, path_within, write_json
from .preprocess import Grid, find_acquisition, preprocess, target_grid
from .publish_arcgis import prepare


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_band(path: Path, expected: Grid | None = None) -> tuple[np.ndarray, Grid]:
    with rasterio.open(path) as source:
        grid = Grid(source.crs, source.transform, source.height, source.width)
        require(source.count == 1 and (expected is None or grid == expected),
                f"Grille ou nombre de bandes incompatible : {path.name}")
        return source.read(1), grid


def _acquisition_audit(root: Path, metadata: dict, grid: Grid, area: np.ndarray, cfg: dict) -> tuple[list, list]:
    sources, scenes = [], []
    for phase in ("before", "after"):
        scene = find_acquisition(root / phase, cfg)
        scenes.append(scene)
        existing = metadata[phase]
        for field in ("acquisition_utc", "product_id", "units", "quantification", "offsets"):
            if field in existing:
                require(scene.metadata.get(field) == existing[field], f"Métadonnée {phase} incohérente : {field}")

        verified = 0
        hashes = scene.metadata.get("cdse", {}).get("sha256", {})
        for filename, expected in hashes.items():
            file = path_within(root / phase, filename)
            received = file_sha256(file)
            require(received == expected, f"Empreinte Sentinel-2 incohérente : {file.name}")
            verified += 1

        bands = {}
        for name, path in scene.bands.items():
            with rasterio.open(path) as source:
                bands[name] = {"crs": str(source.crs), "resolution": list(source.res),
                               "width": source.width, "height": source.height, "dtype": source.dtypes[0]}
        scl = np.zeros(grid.shape, dtype="uint8")
        with rasterio.open(scene.bands["SCL"]) as source:
            reproject(rasterio.band(source, 1), scl, dst_transform=grid.transform, dst_crs=grid.crs,
                      dst_nodata=0, resampling=Resampling.nearest)
        sources.append({
            "phase": phase, "product_id": scene.metadata["product_id"], "acquisition_utc": scene.metadata["acquisition_utc"],
            "hashes_verified": verified, "bands": bands, "scl_counts": dict(sorted(Counter(scl[area].tolist()).items())),
            "scl_grid": scl,
        })
    return sources, scenes


def audit(settings: dict, output: Path) -> dict:
    """Check grid, NBR, dNBR, pixel totals, vector attributes, areas and SCL sensitivity."""
    metadata = json.loads((output / "burn_analysis_metadata.json").read_text(encoding="utf-8"))
    quality = json.loads((output / "preprocessing_quality.json").read_text(encoding="utf-8"))
    require(quality == metadata["quality"] and quality["accepted"], "Rapports de qualité incohérents")
    cfg, severity = settings["sentinel2"], metadata["severity"]
    require(cfg["scl_keep"] == quality["scl_keep"] and severity == settings["severity"],
            "Réglages d’analyse différents des réglages des produits")
    aoi, provenance = verify_aoi(settings)
    require(metadata.get("aoi") == provenance and metadata["event_id"] == provenance["event_id"],
            "Les produits ne correspondent pas à l’AOI canonique")
    grid, area = target_grid(aoi, settings["crs"]["metric"], cfg["resolution_m"])
    mask, _ = read_band(output / "valid_pixel_mask.tif", grid)
    difference, _ = read_band(output / "dnbr.tif", grid)
    classes, _ = read_band(output / "burn_severity.tif", grid)
    common = mask == 1
    require(np.array_equal(mask, np.where(area, common, 255)), "Codes ou emprise du masque incorrects")
    require(np.array_equal(np.isfinite(difference), common), "dNBR et masque divergents")
    require(np.array_equal(classify(difference, severity["thresholds"]), classes), "Classification dNBR divergente")

    indices = []
    for phase in ("before", "after"):
        index, _ = read_band(output / f"nbr_{phase}.tif", grid)
        bands = [read_band(output / f"reflectance_{phase}_{cfg[key]}.tif", grid)[0]
                 for key in ("nir_band", "swir_band")]
        calculated = nbr(*bands, common)
        require(np.array_equal(np.isfinite(index), common)
                and np.allclose(index, calculated, equal_nan=True, atol=1e-7, rtol=0),
                f"NBR {phase} incohérent avec ses réflectances")
        indices.append(index)
    require(np.allclose(indices[0] - indices[1], difference, equal_nan=True, atol=1e-7, rtol=0),
            "dNBR différent de NBR avant − NBR après")
    aoi_pixels, valid_pixels = int(area.sum()), int(common.sum())
    area_ha = grid.pixel_hectares
    require(aoi_pixels == quality["aoi_pixels"] and valid_pixels == quality["common_valid_pixels"]
            and np.isclose(valid_pixels / aoi_pixels, quality["valid_fraction"])
            and np.isclose(area_ha, quality["pixel_hectares"]), "Effectifs ou surfaces du rapport incohérents")

    source = output / "burn_severity.geojson"
    frame = gpd.read_file(source)
    require(frame.crs.to_epsg() == 4326 and frame.is_valid.all() and frame.geometry.notna().all(),
            "GeoJSON de sévérité invalide")
    _, records = prepare(settings, "Severity", source)
    table = pd.read_csv(output / "burn_statistics.csv").set_index("severity_code")
    require(table.index.is_unique and set(table.index) == set(range(1, 7)), "Codes du CSV invalides")
    for col in ("event_id", "before_utc", "after_utc"):
        require(table[col].eq(metadata[col]).all() and frame[col].eq(metadata[col]).all(),
                f"Attribut de provenance incohérent : {col}")

    projected = frame.to_crs(settings["crs"]["metric"])
    frame["projected_ha"] = projected.geometry.area / 10000
    rasterized = rasterize(zip(projected.geometry, projected.severity_code),
                           out_shape=grid.shape, transform=grid.transform, dtype="uint8")
    require(np.array_equal(rasterized, classes), "Le GeoJSON ne se rasterise pas à l’identique")
    counts = []
    thresholds = [np.nan, *severity["thresholds"], np.nan]
    for code in range(1, 7):
        count = int((classes == code).sum())
        subset = frame[frame.severity_code == code]
        row = table.loc[code]
        label, minimum, maximum = severity["labels"][code - 1], thresholds[code - 1], thresholds[code]
        expected = count * area_ha
        require(row.pixel_count == subset.pixel_count.sum() == count
                and np.allclose([row.area_ha, subset.area_ha.sum()], expected, rtol=0, atol=1e-8)
                and np.allclose(subset.projected_ha, subset.pixel_count * area_ha, rtol=0, atol=1e-6)
                and np.isclose(subset.projected_ha.sum(), expected, rtol=0, atol=1e-5)
                and row.severity_class == label and subset.severity_class.eq(label).all()
                and np.allclose([row.dnbr_min, row.dnbr_max], [minimum, maximum], equal_nan=True)
                and np.allclose(pd.to_numeric(subset.dnbr_min), minimum, equal_nan=True)
                and np.allclose(pd.to_numeric(subset.dnbr_max), maximum, equal_nan=True),
                f"Classe {code} incohérente entre raster, CSV, GeoJSON et configuration")
        counts.append({"code": code, "class": label, "pixels": count, "hectares": round(expected, 8),
                       "vector_features": len(subset), "vector_projected_ha": float(subset.projected_ha.sum())})
    require(sum(row["pixels"] for row in counts) == valid_pixels
            and sum(row["vector_features"] for row in counts) == len(records),
            "Total des classes incohérent")

    root = data_dir(settings) / settings["paths"]["sentinel2"]
    sources, scenes = _acquisition_audit(root, metadata, grid, area, cfg)
    for record in sources:
        scl = record.pop("scl_grid")
        record["invalid_common_by_scl"] = dict(sorted(Counter(scl[area & ~common].tolist()).items()))
    excluded = set().union(*(record["invalid_common_by_scl"] for record in sources))
    sensitivity = []
    for code in sorted(excluded - set(cfg["scl_keep"]) - {0}):
        test_cfg = cfg | {"scl_keep": [*cfg["scl_keep"], code]}
        alternative = []
        for scene in scenes:
            bands = preprocess(scene, grid, area, test_cfg)
            alternative.append(nbr(bands[cfg["nir_band"]], bands[cfg["swir_band"]], area))
        test_difference = alternative[0] - alternative[1]
        recovered = ~common & np.isfinite(test_difference)
        recovered_dnbr = test_difference[recovered]
        test_classes = classify(recovered_dnbr, severity["thresholds"])
        impact = test_classes >= 3
        sensitivity.append({
            "added_scl_code": code, "recovered_pixels": int(recovered.sum()),
            "original_valid_dnbr_changed": int(np.count_nonzero(common & (test_difference != difference))),
            "recovered_by_severity_code": {k: int((test_classes == k).sum()) for k in range(1, 7)},
            "recovered_dnbr_ge_0_10_pixels": int(impact.sum()),
            "recovered_dnbr_ge_0_10_ha": round(int(impact.sum()) * area_ha, 8),
            "recovered_min_dnbr": float(recovered_dnbr.min()) if recovered.any() else None,
            "recovered_max_dnbr": float(recovered_dnbr.max()) if recovered.any() else None,
        })

    geod = Geod(ellps="WGS84")
    flat_aoi = gpd.GeoSeries([aoi], crs=4326).to_crs(settings["crs"]["metric"])[0]
    boundary_band = rasterize([(flat_aoi.boundary.buffer(30), 1)], out_shape=grid.shape,
                              transform=grid.transform, dtype="uint8").astype(bool)
    geodesic_ha = abs(geod.geometry_area_perimeter(aoi)[0]) / 10000
    values = difference[common]
    return {
        "event_id": metadata["event_id"], "aoi": provenance, "crs": str(grid.crs), "grid_shape": list(grid.shape),
        "aoi_pixels": aoi_pixels, "common_valid_pixels": valid_pixels, "invalid_pixels": aoi_pixels - valid_pixels,
        "valid_fraction": valid_pixels / aoi_pixels, "pixel_area_ha": area_ha,
        "aoi_geodesic_ha": geodesic_ha, "aoi_projected_ha": flat_aoi.area / 10000,
        "aoi_rasterized_ha": round(aoi_pixels * area_ha, 8), "classified_ha": round(valid_pixels * area_ha, 8),
        "vector_projected_ha": float(frame.projected_ha.sum()), "vector_features": len(records),
        "vector_raster_differing_pixels": 0,
        "potentially_affected_ha": round(sum(row["hectares"] for row in counts[2:]), 8),
        "moderate_high_and_high_ha": round(sum(row["hectares"] for row in counts[4:]), 8),
        "affected_threshold_dnbr": severity["thresholds"][1],
        "aoi_boundary_diagnostic": {"buffer_m": 30,
                                    "affected_pixels": int((boundary_band & (classes >= 3)).sum()),
                                    "moderate_high_and_high_pixels": int((boundary_band & (classes >= 5)).sum())},
        "classes": counts, "minimum_dnbr": float(values.min()), "maximum_dnbr": float(values.max()),
        "negative_dnbr_pixels": int((values < 0).sum()), "zero_dnbr_pixels": int((values == 0).sum()),
        "sources": sources, "scl_sensitivity_diagnostic_only": sensitivity,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    settings = load_settings()
    output = args.input or output_dir(settings) / "burn"
    result = audit(settings, output)
    write_json(args.report or output / "burn_validation.json", result)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
