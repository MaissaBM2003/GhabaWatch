"""Run a live, historical or synthetic alert cycle."""
import argparse
from datetime import datetime, timezone
import logging
import os
from pathlib import Path
import smtplib

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

from .alert_storage import History
from .config import data_dir, file_sha256, load_settings, output_dir, write_geojson, write_json, zone_shapes
from .detect_nearby_fires import find_alerts
from .download_fires import SourceError, StaleSourceError, fetch_live, load_firms, normalize_fires
from .download_villages import load_villages
from .historical_villages import load_frozen
from .send_alert import SMTPSettings, message, submit

MODES = ("LIVE_DRY_RUN", "HISTORICAL_REPLAY", "SYNTHETIC_TEST", "LIVE_SEND")


def synthetic(settings: dict, distance: float = 1500) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    metric = settings["crs"]["metric"]
    point = zone_shapes(settings).to_crs(metric).iloc[0].centroid
    fire = Point(point.x + distance, point.y)
    villages = gpd.GeoDataFrame({"village_id": ["synthetic/1"], "name": ["Village fictif"],
                                 "zone": ["jendouba"]}, geometry=[point], crs=metric)
    fires = gpd.GeoDataFrame({"fire_id": [f"synthetic-{distance}"],
                              "detected_at_utc": ["2026-08-28T00:00:00Z"], "satellite": ["Fictif"],
                              "confidence": ["nominal"], "frp": [1.0], "source": ["Fixture synthétique"]},
                              geometry=[fire], crs=metric)
    return fires, villages


def replay_fires(settings: dict) -> gpd.GeoDataFrame:
    data, _ = load_firms(settings)
    event = settings["event"]
    bounds = zone_shapes(settings, settings["alert"]["distance_threshold_m"])[event["zone"]].bounds
    west, south, east, north = bounds
    selected = data[data.acq_date.between(*event["dates"]) & data["type"].eq(event["type"])
                    & data.longitude.between(west, east) & data.latitude.between(south, north)]
    return normalize_fires(selected, "NASA FIRMS VIIRS historique")


def run(settings: dict, mode: str | None = None, *, approved: bool = False,
        distance: float = 1500, local_villages: Path | None = None, refresh_villages: bool = False) -> dict:
    mode = (mode or os.getenv("GW_ALERT_MODE") or settings["alert"]["mode"]).upper()
    if mode not in MODES:
        raise ValueError(f"Mode inconnu : {mode}")
    if refresh_villages and (not mode.startswith("LIVE_") or local_villages is not None):
        raise ValueError("Le rafraîchissement OSM est réservé au mode live sans fichier local")
    smtp = None
    if mode == "LIVE_SEND":
        dry_run = os.getenv("DRY_RUN", str(settings["alert"]["dry_run"])).strip().lower()
        if not approved or dry_run != "false":
            raise ValueError("LIVE_SEND requiert DRY_RUN=false et une approbation explicite")
        smtp = SMTPSettings.from_env()
    output = output_dir(settings) / "alerts" / mode.lower()
    health = {"status": "synthetic", "mode": mode}
    write_json(output / "run_summary.json", {"status": "started", "mode": mode})
    if mode == "SYNTHETIC_TEST":
        fires, villages = synthetic(settings, distance)
    else:
        if mode == "HISTORICAL_REPLAY":
            event = settings["event"]
            fires = replay_fires(settings)
            health["status"] = "historical"
            if local_villages is None:
                villages, snapshot = load_frozen(settings)
                health["village_snapshot_sha256"] = snapshot["sha256"]
                health["village_snapshot_features"] = snapshot["features"]
            else:
                villages = load_villages(settings, local=local_villages, publish_local=False)
                health["village_snapshot"] = "explicit_local_override"
            villages = villages[villages.zone.eq(event["zone"])]
        else:
            try:
                fires, result = fetch_live(settings)
                health.update(result)
            except SourceError as exc:
                health.update(status="stale" if isinstance(exc, StaleSourceError) else "failed",
                              error=str(exc), checked_utc=datetime.now(timezone.utc).isoformat())
                write_json(output / "run_summary.json", health)
                raise
            villages = load_villages(settings, local=local_villages, refresh=refresh_villages)
    alerts = find_alerts(fires, villages, settings, mode)
    alert_file = output / "alerts.geojson"
    write_geojson(alert_file, alerts)
    base = data_dir(settings) / settings["paths"]["history"]
    history_file = base if mode.startswith("LIVE_") else base.with_stem(f"{base.stem}_{mode.lower()}")
    history = History(history_file)
    summary = health | {"alerts": len(alerts), "fires": len(fires), "villages": len(villages),
                        "alerts_geojson_sha256": file_sha256(alert_file),
                        "simulated": 0, "sent": 0, "failed": 0, "pending": 0, "duplicates": 0}
    for alert in alerts.drop(columns="geometry").to_dict("records"):
        alert_id = alert["alert_id"]
        history.register(alert_id, mode)
        if smtp is None:
            if history.simulate(alert_id):
                logging.info("Simulation %s : %s", alert_id, message(alert)["Subject"])
                summary["simulated"] += 1
            else:
                summary["duplicates"] += 1
        else:
            mail = message(alert, smtp)
            if not history.claim(alert_id):
                summary["duplicates"] += 1
                continue
            try:
                submit(mail, smtp)
            except smtplib.SMTPResponseException as exc:
                state = "failed" if 400 <= exc.smtp_code < 500 else "rejected"
                history.finish(alert_id, state, f"{type(exc).__name__} {exc.smtp_code}")
                summary["failed"] += 1
            except (smtplib.SMTPRecipientsRefused, smtplib.SMTPNotSupportedError) as exc:
                history.finish(alert_id, "rejected", type(exc).__name__)
                summary["failed"] += 1
            except (OSError, smtplib.SMTPException) as exc:
                # The transport can fail after server acceptance; leave it for reconciliation.
                history.finish(alert_id, "pending", type(exc).__name__)
                summary["pending"] += 1
            else:
                history.finish(alert_id, "sent")
                summary["sent"] += 1
    write_json(output / "run_summary.json", summary)
    logging.info("Bilan : %s", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--approve-email", action="store_true")
    parser.add_argument("--synthetic-distance", type=float, default=1500)
    parser.add_argument("--villages", type=Path)
    parser.add_argument("--refresh-villages", action="store_true")
    args = parser.parse_args()
    run(load_settings(), args.mode, approved=args.approve_email,
        distance=args.synthetic_distance, local_villages=args.villages,
        refresh_villages=args.refresh_villages)


if __name__ == "__main__":
    main()
