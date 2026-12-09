"""Reproduce the FIRMS pilot-zone exports and the selected event search area."""
import argparse

import geopandas as gpd
import pandas as pd

from .aoi import EVENT_METADATA, canonical_aoi, persist_aoi
from .burn_figures import figure, write_figures
from .config import data_dir, load_settings, path_within, write_json
from .download_fires import load_firms, regional_firms


def explore(settings: dict, *, regenerate_aoi: bool = False) -> dict:
    output = data_dir(settings) / "processed"
    output.mkdir(parents=True, exist_ok=True)
    data, inventory = load_firms(settings)
    pilot = regional_firms(data[data.acq_date.between(*settings["firms"]["dates"])], settings)
    summary = pd.crosstab(pilot.zone, pilot.satellite).reindex(
        index=[b["name"] for b in settings["areas"].values()],
        columns=list(settings["firms"]["files"]), fill_value=0)
    summary["Total"] = summary.sum(axis=1)

    event = settings["event"]
    zone_name = settings["areas"][event["zone"]]["name"]
    event_rows = pilot[pilot.zone.eq(zone_name) & pilot["type"].eq(event["type"])
                       & pilot.acq_date.between(*event["dates"])]
    fire = event_rows.sort_values(["detected_at_utc", "satellite", "longitude", "latitude"])
    if fire.empty:
        raise ValueError(f"Aucune détection FIRMS pour {event['id']}")
    aoi = canonical_aoi(fire, settings)
    counts = fire.confidence.value_counts()
    metadata = {
        "event_id": event["id"], "first_observed_date": fire.acq_date.min(),
        "last_observed_date": fire.acq_date.max(), "end_date_confirmed": False,
        "reported_containment_date": event["reported_containment_date"],
        "containment_source": event["containment_source"],
        "archive_end_date": data.acq_date.max(), "archive_rows": int(inventory.lignes.sum()),
        "exact_duplicates_removed": int(inventory.lignes.sum() - len(data)),
        "detections": len(fire), "confidence": {label: int(counts.get(code, 0)) for label, code in
                                               [("low", "l"), ("nominal", "n"), ("high", "h")]},
        "center_latitude": fire.latitude.mean(), "center_longitude": fire.longitude.mean(),
        "max_frp_mw": fire.frp.max(), "median_frp_mw": fire.frp.median(),
        "aoi_bbox_lonlat": list(aoi.bounds), "aoi_buffer_m": event["aoi_buffer_m"], "crs": "EPSG:4326",
        "source": "NASA FIRMS VIIRS Collection 2 standard", "input_files": inventory.to_dict("records"),
    }
    metadata["aoi"] = persist_aoi(settings, aoi, metadata, regenerate=regenerate_aoi)
    write_json(path_within(data_dir(settings), EVENT_METADATA), metadata)
    inventory.to_csv(output / "firms_source_inventory.csv", index=False)
    pilot.to_csv(output / "firms_pilot_zones.csv", index=False)
    summary.to_csv(output / "firms_zone_summary.csv")
    fire.to_csv(path_within(output, event["filename"]), index=False)
    images = {}
    with figure(images, "bargou_hotspots.png", (8, 6)) as (fig, ax):
        gpd.GeoSeries([aoi], crs=4326).boundary.plot(ax=ax, color="#256581", label="Zone de recherche")
        for code, label, marker in [("l", "Faible", "x"), ("n", "Nominale", "o"), ("h", "Élevée", "^")]:
            subset = fire[fire.confidence.eq(code)]
            scatter = ax.scatter(subset.longitude, subset.latitude, c=subset.frp, cmap="YlOrRd",
                                 vmin=0, vmax=max(1, fire.frp.max()), marker=marker, label=label)
        fig.colorbar(scatter, ax=ax, label="FRP (MW)")
        ax.set(title="Points chauds VIIRS · Jebel Bargou", xlabel="Longitude (°E)", ylabel="Latitude (°N)")
        ax.ticklabel_format(useOffset=False)
        ax.legend()
    write_figures(output, images)
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regenerate-aoi", action="store_true", help="Autoriser la révision de l’AOI existante")
    args = parser.parse_args()
    print(explore(load_settings(), regenerate_aoi=args.regenerate_aoi))
