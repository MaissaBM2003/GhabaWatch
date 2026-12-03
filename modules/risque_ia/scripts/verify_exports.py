"""Vérification des exports réels de deux dates, puis restauration de la date configurée."""
from pathlib import Path
import sys
import pandas as pd

module = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(module))
from risque_ia.common import digest, load_config, read_json, write_json
from risque_ia.export import export_date, validate_geojson
from risque_ia.grid import load_grid

cfg = load_config()
model_path = cfg["data_dir"] / "models" / "random_forest.joblib"
before = digest(model_path)
dates = [cfg["export_date"], str((pd.Timestamp(cfg["export_date"]) + pd.Timedelta(days=1)).date())]
legends, counts = [], []
for date in dates:
    export_date(cfg, date)
    counts.append(validate_geojson(cfg["output_dir"] / "GW_IA_RisqueFeu.geojson", len(load_grid(cfg, forest=True))))
    legends.append(read_json(cfg["output_dir"] / "risk_legend.json")["boundaries_score"])
assert legends[0] == legends[1], "La légende doit rester fixe."
assert digest(model_path) == before, "Le modèle ne doit pas être réentraîné."
export_date(cfg, cfg["export_date"])
write_json(cfg["output_dir"] / "export_verification.json", {
    "dates_verified": dates, "polygons_per_date": counts, "fixed_boundaries": legends[0],
    "unchanged_model_sha256": before, "restored_date": cfg["export_date"],
    "geojson_valid": True, "data_kind": "REAL WorldCover / ERA5 / NOAA20 2022–2025 training"})
print("Deux dates vérifiées, légende identique, modèle inchangé, date configurée restaurée.")
