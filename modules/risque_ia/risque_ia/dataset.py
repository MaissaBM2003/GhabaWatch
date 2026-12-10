from __future__ import annotations

import numpy as np
import pandas as pd

from .common import FEATURES, write_json
from .grid import load_grid
from .sources import DAILY


def weather_features(weather, cfg):
    """Variables datées J, puis étiquetées J+1. Aucun accès aux observations cibles."""
    frames = []
    lookback = cfg["dry_spell_lookback_days"]
    for zone, group in weather.groupby("zone"):
        group = group.copy()
        group["date"] = pd.to_datetime(group.date)
        if group.date.duplicated().any():
            raise ValueError("Dates météo dupliquées.")
        group = group.set_index("date").sort_index()
        group = group.reindex(pd.date_range(group.index.min(), group.index.max(), freq="D"))
        rain = group.precipitation_sum
        group["rain_7d"] = rain.rolling(7, min_periods=7).sum()
        dry = rain.lt(cfg["rain_threshold_mm"]).to_numpy()
        counts, run = [], 0
        for is_dry in dry:
            run = min(run + 1, lookback) if is_dry else 0
            counts.append(run)
        group["dry_days"] = np.where(rain.rolling(lookback, min_periods=lookback).count().eq(lookback), counts, np.nan)
        group["zone"] = zone
        group["date_information"] = group.index
        group["date_cible"] = group.index + pd.Timedelta(days=1)
        frames.append(group[["zone", "date_cible", "date_information", *FEATURES[1:]]])
    return pd.concat(frames, ignore_index=True)


def expand_features(cfg, date=None):
    grid = load_grid(cfg, forest=True)
    weather = pd.read_csv(cfg["data_dir"] / "processed" / "weather.csv")
    daily = weather_features(weather, cfg)
    if date:
        daily = daily[daily.date_cible.eq(pd.Timestamp(date))]
    else:
        daily = daily[daily.date_cible.between(pd.Timestamp(cfg["start_date"]), pd.Timestamp(cfg["end_date"]))
                      & daily.date_cible.dt.month.isin(cfg["season_months"])]
    daily = daily.dropna(subset=FEATURES[1:])
    return grid[["cell_id", "zone", "tree_fraction"]].merge(daily, on="zone", how="inner")


def build_dataset(cfg):
    rows = expand_features(cfg)
    rows["date_cible"] = rows.date_cible.dt.strftime("%Y-%m-%d")
    coverage = pd.read_csv(cfg["data_dir"] / "processed" / "firms_coverage.csv")
    detections = pd.read_csv(cfg["data_dir"] / "processed" / "firms_detections.csv")
    eligible = rows.merge(coverage.assign(available=True), on=["zone", "date_cible"], how="left")
    excluded = eligible[eligible.available.isna()].groupby(["zone", "date_cible"]).size()
    write_json(cfg["output_dir"] / "missing_firms_days.json", [
        {"zone": zone, "date_cible": day, "excluded_cell_days": int(n)} for (zone, day), n in excluded.items()])
    # Les périodes non couvertes sont supprimées AVANT toute attribution de zéro.
    rows = eligible[eligible.available.eq(True)].drop(columns="available")
    positives = detections[["cell_id", "date_cible"]].drop_duplicates().assign(target=1)
    rows = rows.merge(positives, on=["cell_id", "date_cible"], how="left")
    rows["target"] = rows.target.fillna(0).astype("int8")
    rows["year"] = pd.to_datetime(rows.date_cible).dt.year
    if rows.empty:
        raise ValueError("Aucun maille-jour disponible après contrôle FIRMS/météo.")
    if rows.duplicated(["cell_id", "date_cible"]).any():
        raise ValueError("Doublons maille-jour.")
    rows.to_csv(cfg["data_dir"] / "processed" / "dataset.csv.gz", index=False)
    counts = rows.groupby(["year", "zone"]).agg(cell_days=("target", "size"), positives=("target", "sum")).reset_index()
    counts.to_csv(cfg["output_dir"] / "counts_year_zone.csv", index=False)
    print(counts.to_string(index=False))
    return rows


def partitions(rows, cfg, require_test=True):
    result = {}
    for split, key in [("train", "train_years"), ("validation", "validation_years"), ("test", "test_years")]:
        result[split] = rows[rows.year.isin(cfg[key])].copy()
    required = ["train", "validation", "test"] if require_test else ["train", "validation"]
    if any(result[name].empty for name in required):
        missing = [name for name in required if result[name].empty]
        raise ValueError(f"Partitions sans données : {missing}. Compléter les archives ; ne pas mélanger les années.")
    if not (result["train"].date_cible.max() < result["validation"].date_cible.min()):
        raise ValueError("Séparation chronologique invalide.")
    if not result["test"].empty and result["validation"].date_cible.max() >= result["test"].date_cible.min():
        raise ValueError("Séparation chronologique invalide.")
    return result
