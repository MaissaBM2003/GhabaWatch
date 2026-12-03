"""Load the original FIRMS archives and query bounded Living Atlas detections."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

from .config import data_dir, get_json, http_session, load_settings, write_json, zone_shapes

REQUIRED = {"latitude", "longitude", "acq_date", "acq_time", "satellite", "instrument",
            "confidence", "frp", "type"}
SATELLITES = {"N20": "NOAA-20", "N21": "NOAA-21", "S-NPP": "Suomi NPP",
              "N": "Suomi NPP", "NPP": "Suomi NPP"}
CONFIDENCE = {"l": "low", "n": "nominal", "h": "high", "low": "low",
              "nominal": "nominal", "high": "high"}
FIRE_COLUMNS = ["fire_id", "detected_at_utc", "satellite", "confidence", "frp", "source"]


class SourceError(RuntimeError):
    """A source query failed before a fresh regional result was available."""


class StaleSourceError(SourceError):
    """The feed is older than the configured freshness limit."""


def acquisition_time(date: pd.Series, time: pd.Series) -> pd.Series:
    """Parse the UTC acquisition date and a zero-padded FIRMS HHMM value."""
    times = time.astype("string").str.strip().str.replace(r"\.0$", "", regex=True).str.zfill(4)
    date = pd.to_datetime(date, errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
    return pd.to_datetime(date + " " + times, format="%Y-%m-%d %H%M", errors="coerce", utc=True)


def read_firms(path: Path, satellite: str) -> tuple[pd.DataFrame, dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Archive FIRMS manquante : {path}")
    part = pd.read_csv(path, dtype={"acq_time": "string"})
    if missing := REQUIRED.difference(part.columns):
        raise ValueError(f"{path.name} : colonnes manquantes {sorted(missing)}")
    inventory = {
        "fichier": path.name, "satellite": satellite, "lignes": len(part),
        "source": "NASA FIRMS VIIRS Collection 2 standard",
        "missing_values": str(part.isna().sum().to_dict()),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    if part.empty or set(part.satellite) != {satellite} or set(part.instrument) != {"VIIRS"}:
        raise ValueError(f"Archive vide ou source inattendue : {path.name}")
    for name in ("latitude", "longitude", "frp", "type"):
        part[name] = pd.to_numeric(part[name], errors="coerce")
    times = acquisition_time(part.acq_date, part.acq_time)
    valid = (part.latitude.between(-90, 90) & part.longitude.between(-180, 180)
             & times.notna() & part.frp.between(0, float("inf"), inclusive="left")
             & part.confidence.isin(["l", "n", "h"]) & part["type"].isin(range(4)))
    if not valid.all():
        raise ValueError(f"{path.name} : {(~valid).sum()} lignes invalides (date, coordonnées ou champs requis)")
    part["acq_date"] = times.dt.strftime("%Y-%m-%d")
    part["acq_time"] = times.dt.strftime("%H%M")
    part["detected_at_utc"] = times.dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    inventory.update(debut=part.acq_date.min(), fin=part.acq_date.max())
    return part, inventory


def load_firms(settings: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    directory = data_dir(settings) / "raw/firms"
    parts, sources = zip(*(read_firms(directory / filename, sat)
                           for sat, filename in settings["firms"]["files"].items()))
    return pd.concat(parts, ignore_index=True).drop_duplicates(), pd.DataFrame(sources)


def regional_firms(data: pd.DataFrame, settings: dict) -> pd.DataFrame:
    parts = []
    for area in settings["areas"].values():
        mask = (data.longitude.between(area["west"], area["east"])
                & data.latitude.between(area["south"], area["north"]))
        parts.append(data[mask].assign(zone=area["name"]))
    return pd.concat(parts, ignore_index=True)


def stable_id(*parts: object) -> str:
    return hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:32]


def normalize_fires(data: pd.DataFrame, source: str) -> gpd.GeoDataFrame:
    if data.empty:
        return gpd.GeoDataFrame(columns=FIRE_COLUMNS, geometry=[], crs=4326)
    data = data.copy()
    data["satellite"] = data.satellite.astype("string").str.strip().replace(SATELLITES).fillna("unknown")
    data["confidence"] = data.confidence.astype("string").str.lower().str.strip().map(CONFIDENCE).fillna("unknown")
    data["frp"] = pd.to_numeric(data.frp, errors="coerce")
    data["frp"] = data.frp.where(data.frp.between(0, float("inf"), inclusive="left"))
    data["source"] = source
    data["fire_id"] = [stable_id(source, sat, stamp, f"{lon:.5f}", f"{lat:.5f}")
                       for sat, stamp, lon, lat in zip(data.satellite, data.detected_at_utc,
                                                       data.longitude, data.latitude)]
    data = data.drop_duplicates("fire_id")
    return gpd.GeoDataFrame(data[FIRE_COLUMNS], geometry=gpd.points_from_xy(data.longitude, data.latitude), crs=4326)


def fetch_live(settings: dict, now: datetime | None = None, session=None) -> tuple[gpd.GeoDataFrame, dict]:
    """Check service freshness, then fetch every regional detection via object IDs."""
    cfg = settings["alert"]
    now = now or datetime.now(timezone.utc)
    endpoint = cfg["viirs"]
    cutoff = now - timedelta(hours=cfg["lookback_hours"])
    query_url = endpoint + "/query"
    client = session or http_session()
    try:
        schema = get_json(client, endpoint, f="json")
        fields = {field["name"]: field["type"] for field in schema["fields"]}
        oid = next(field for field in fields if fields[field] == "esriFieldTypeOID")
        required = {"acq_date", "acq_time", "satellite", "confidence", "frp"}
        if not required <= fields.keys():
            raise SourceError(f"Schéma VIIRS incomplet : {sorted(required - fields.keys())}")
        edit = schema["editingInfo"]["dataLastEditDate"]
        updated = datetime.fromtimestamp(edit / 1000, timezone.utc)
        if not (now - timedelta(hours=cfg["max_source_age_hours"]) <= updated <= now + timedelta(minutes=10)):
            raise StaleSourceError(f"Dernière mise à jour Living Atlas : {updated.isoformat()}")
        where = (f"hours_old >= 0 AND hours_old <= {int(cfg['lookback_hours'])}"
                 if "hours_old" in fields else "1=1")
        records, seen = [], set()
        limit = min(max(1, int(schema.get("maxRecordCount", 500))), 200)
        for polygon in zone_shapes(settings, cfg["distance_threshold_m"]):
            listing = get_json(
                client, query_url, f="json", where=where, inSR=4326, returnIdsOnly="true",
                geometry=",".join(map(str, polygon.bounds)), geometryType="esriGeometryEnvelope",
                spatialRel="esriSpatialRelIntersects",
            )
            if listing.get("exceededTransferLimit") or "objectIds" not in listing:
                raise SourceError("Liste régionale des identifiants VIIRS incomplète")
            ids = sorted(set(listing["objectIds"] or []) - seen)
            seen.update(ids)
            for start in range(0, len(ids), limit):
                page = get_json(client, query_url, f="json", outSR=4326, returnGeometry="true",
                                objectIds=",".join(map(str, ids[start:start + limit])),
                                outFields=",".join(sorted(required | {oid})))
                if page.get("exceededTransferLimit") or len(page["features"]) != len(ids[start:start + limit]):
                    raise SourceError("Flux VIIRS modifié ou tronqué pendant la lecture ; réessayer")
                if page["features"] and page.get("spatialReference", {}).get("wkid") != 4326:
                    raise SourceError("Le flux VIIRS n’a pas renvoyé EPSG:4326")
                for feature in page["features"]:
                    coords = feature["geometry"]
                    records.append(feature["attributes"] | {"longitude": coords["x"], "latitude": coords["y"]})
        data = pd.DataFrame(records)
        if not data.empty:
            dates = data.acq_date
            if fields["acq_date"] == "esriFieldTypeDate":
                dates = pd.to_datetime(dates, unit="ms", utc=True)
            times = acquisition_time(dates, data.acq_time)
            valid = (times.notna() & data.longitude.between(-180, 180) & data.latitude.between(-90, 90))
            if not valid.all():
                raise SourceError(f"Valeurs VIIRS invalides : {(~valid).sum()}")
            data["detected_at_utc"] = times.dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            data = data[times.between(cutoff, now)]
        fires = normalize_fires(data, "ArcGIS Living Atlas VIIRS")
        status = {"status": "ok" if len(fires) else "ok_empty", "detected": len(fires),
                  "updated_utc": updated.isoformat(), "queried_utc": now.isoformat()}
        write_json(data_dir(settings) / "raw/viirs_live/latest_success.json",
                   status | {"records": json.loads(fires.to_json(drop_id=True))})
        logging.info("Living Atlas : %s", status)
        return fires, status
    except (requests.RequestException, KeyError, ValueError, TypeError, StopIteration) as error:
        raise SourceError(f"Échec du service VIIRS ({type(error).__name__})") from error
    finally:
        if session is None:
            client.close()


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    fetch_live(load_settings())
