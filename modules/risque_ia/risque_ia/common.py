from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1]
FEATURES = ["tree_fraction", "temperature_2m_max", "relative_humidity_2m_mean",
            "wind_speed_10m_max", "rain_7d", "dry_days"]
CLASSES = ["faible", "modéré", "élevé", "très élevé", "extrême"]
COLORS = ["#2c7bb6", "#abd9e9", "#ffffbf", "#fdae61", "#d7191c"]


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


def load_config(path=None):
    path = Path(path or MODULE / "config.json").resolve()
    cfg = read_json(path)
    for name in ("data_dir", "output_dir"):
        cfg[name] = (path.parent / cfg[name]).resolve()
        cfg[name].mkdir(parents=True, exist_ok=True)
    if cfg["timezone"] != "Africa/Tunis":
        raise ValueError("Les journées doivent utiliser Africa/Tunis.")
    if not 0 < cfg["tree_fraction_min"] <= 1:
        raise ValueError("tree_fraction_min doit appartenir à ]0, 1].")
    years = [cfg[k] for k in ("train_years", "validation_years", "test_years")]
    if any(not y for y in years) or not (max(years[0]) < min(years[1]) <= max(years[1]) < min(years[2])):
        raise ValueError("Partitions chronologiques non vides et disjointes obligatoires.")
    return cfg


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def record_source(cfg, key, details):
    path = cfg["data_dir"] / "sources.json"
    doc = read_json(path) if path.exists() else {}
    doc[key] = {"retrieved_at_utc": datetime.now(timezone.utc).isoformat(), **details}
    write_json(path, doc)
