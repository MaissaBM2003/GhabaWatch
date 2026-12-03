"""Reproduce the FIRMS pilot-zone exports and the selected event search area."""
import argparse

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

from .config import data_dir, load_settings, write_geojson, write_json, zone_shapes
from .download_fires import load_firms, regional_firms


def explore(settings: dict) -> dict:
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
    points = gpd.GeoSeries(gpd.points_from_xy(fire.longitude, fire.latitude), crs=4326)
    metric = settings["crs"]["metric"]
    zone = zone_shapes(settings).to_crs(metric)[event["zone"]]
    aoi_metric = points.to_crs(metric).union_all().convex_hull.buffer(event["aoi_buffer_m"])
    aoi = gpd.GeoSeries([aoi_metric.intersection(zone)], crs=metric).to_crs(4326)[0]
    write_geojson(data_dir(settings) / settings["paths"]["aoi"], gpd.GeoDataFrame(
        {"event_id": [event["id"]], "purpose": ["Zone de recherche Sentinel-2"]}, geometry=[aoi], crs=4326,
    ))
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
    write_json(output / "bargou_event_metadata.json", metadata)
    inventory.to_csv(output / "firms_source_inventory.csv", index=False)
    pilot.to_csv(output / "firms_pilot_zones.csv", index=False)
    summary.to_csv(output / "firms_zone_summary.csv")
    fire.to_csv(output / event["filename"], index=False)
    fig, ax = plt.subplots(figsize=(8, 6))
    gpd.GeoSeries([aoi], crs=4326).boundary.plot(ax=ax, color="#256581", label="Zone de recherche")
    for code, label, marker in [("l", "Faible", "x"), ("n", "Nominale", "o"), ("h", "Élevée", "^")]:
        subset = fire[fire.confidence.eq(code)]
        scatter = ax.scatter(subset.longitude, subset.latitude, c=subset.frp, cmap="YlOrRd",
                             vmin=0, vmax=max(1, fire.frp.max()), marker=marker, label=label)
    fig.colorbar(scatter, ax=ax, label="FRP (MW)")
    ax.set(title="Points chauds VIIRS · Jebel Bargou", xlabel="Longitude (°E)", ylabel="Latitude (°N)")
    ax.ticklabel_format(useOffset=False)
    ax.legend()
    fig.savefig(output / "bargou_hotspots.png", dpi=180, bbox_inches="tight")
    plt.close(fig)
    return metadata


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(explore(load_settings()))
