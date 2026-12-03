"""Run a Sentinel-2 pre/post assessment and export georeferenced evidence."""
import argparse
from datetime import date
import logging
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
import numpy as np
from rasterio.plot import plotting_extent

from .classify_severity import classify, polygons, statistics
from .compute_dnbr import dnbr, nbr
from .config import data_dir, load_settings, output_dir, write_geojson, write_json
from .download_sentinel2 import load_aoi
from .preprocess import find_acquisition, preprocess, target_grid, write_raster


def plot_outputs(output: Path, grid, first, second, classified, severity: dict) -> None:
    extent = plotting_extent(first, grid.transform)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), layout="constrained")
    for ax, array, title in zip(axes, (first, second), ("NBR avant", "NBR après")):
        image = ax.imshow(array, extent=extent, cmap="BrBG", vmin=-1, vmax=1)
        ax.set_title(title)
        ax.set_xlabel("Est (m)")
    axes[0].set_ylabel("Nord (m)")
    fig.colorbar(image, ax=axes, shrink=0.7, label="NBR")
    fig.savefig(output / "before_after_comparison.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 6), layout="constrained")
    cmap = ListedColormap(severity["colors"])
    image = ax.imshow(np.ma.masked_equal(classified, 0), extent=extent, cmap=cmap,
                      norm=BoundaryNorm(np.arange(0.5, 7), cmap.N))
    bar = fig.colorbar(image, ax=ax, ticks=range(1, 7))
    bar.ax.set_yticklabels(severity["labels"])
    ax.set(title="Classes indicatives de dNBR", xlabel="Est (m)", ylabel="Nord (m)")
    fig.savefig(output / "burn_severity.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def run(settings: dict, before: Path, after: Path, output: Path) -> dict:
    cfg = settings["sentinel2"]
    write_json(output / "preprocessing_quality.json", {"accepted": False, "status": "started"})
    first, second = find_acquisition(before, cfg), find_acquisition(after, cfg)
    dates = [date.fromisoformat(a.metadata["acquisition_utc"][:10]) for a in (first, second)]
    events = [date.fromisoformat(stamp) for stamp in settings["event"]["dates"]]
    if not dates[0] < events[0] <= events[1] < dates[1]:
        raise ValueError("Les acquisitions doivent encadrer les observations de l’événement")
    minimum_after = settings["event"]["earliest_postfire_date"]
    if dates[1] < date.fromisoformat(minimum_after):
        raise ValueError(f"La scène après doit être acquise à partir du {minimum_after} d’après la chronologie")
    grid, area = target_grid(load_aoi(settings), settings["crs"]["metric"], cfg["resolution_m"])
    aligned = [preprocess(acq, grid, area, cfg) for acq in (first, second)]
    indices = [nbr(pair[cfg["nir_band"]], pair[cfg["swir_band"]], area) for pair in aligned]
    difference = dnbr(*indices, grid, grid)
    common = np.isfinite(difference)
    quality = {
        "aoi_pixels": int(area.sum()), "common_valid_pixels": int(common.sum()),
        "valid_fraction": float(common.sum() / area.sum()),
        "before_valid_fraction": float(np.isfinite(indices[0]).sum() / area.sum()),
        "after_valid_fraction": float(np.isfinite(indices[1]).sum() / area.sum()),
        "minimum_valid_fraction": cfg["min_valid_fraction"], "scl_keep": cfg["scl_keep"],
        "crs": str(grid.crs), "pixel_hectares": grid.pixel_hectares,
    }
    quality["accepted"] = bool(common.any() and quality["valid_fraction"] >= cfg["min_valid_fraction"])
    if not quality["accepted"]:
        write_json(output / "preprocessing_quality.json", quality)
        raise ValueError(f"Paire rejetée : {quality['valid_fraction']:.1%} de pixels valides communs")
    severity = settings["severity"]
    classified = classify(difference, severity["thresholds"])
    event = {"event_id": settings["event"]["id"], "before_utc": first.metadata["acquisition_utc"],
             "after_utc": second.metadata["acquisition_utc"]}
    for phase, pair, index in zip(("before", "after"), aligned, indices):
        for band, values in pair.items():
            write_raster(output / f"reflectance_{phase}_{band}.tif", values, grid, np.nan)
        write_raster(output / f"nbr_{phase}.tif", np.where(common, index, np.nan), grid, np.nan)
    write_raster(output / "dnbr.tif", difference, grid, np.nan)
    write_raster(output / "burn_severity.tif", classified, grid, 0)
    write_raster(output / "valid_pixel_mask.tif", np.where(area, common, 255).astype("uint8"), grid, 255)
    table = statistics(classified, grid, severity).assign(**event)
    table.to_csv(output / "burn_statistics.csv", index=False)
    write_geojson(output / "burn_severity.geojson", polygons(classified, grid, severity, event))
    plot_outputs(output, grid, *indices, classified, severity)
    metadata = event | {"before": first.metadata, "after": second.metadata, "quality": quality,
                        "reported_containment_date": settings["event"]["reported_containment_date"],
                        "severity": severity, "validation": "indicative_unvalidated",
                        "interpretation": "Changements spectraux et classes indicatives"}
    write_json(output / "burn_analysis_metadata.json", metadata)
    write_json(output / "preprocessing_quality.json", quality)
    logging.info("Couverture valide commune : %.1f %%", quality["valid_fraction"] * 100)
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path)
    parser.add_argument("--after", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    settings = load_settings()
    root = data_dir(settings) / settings["paths"]["sentinel2"]
    run(settings, args.before or root / "before", args.after or root / "after",
        args.output or output_dir(settings) / "burn")


if __name__ == "__main__":
    main()
