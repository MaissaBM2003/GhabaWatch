"""Tester un modèle figé sur deux exports nationaux SP/NRT, sans modifier son jeu historique.

Sans bornes de couverture propres à chaque traitement, les métriques sont conditionnelles à la complétude
de chaque journée UTC représentée dans l'export national AVANT tout filtre spatial.
Cette hypothèse est enregistrée, jamais présentée comme une preuve instrumentale.
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from .common import CLASSES, FEATURES, digest, read_json, write_json
from .dataset import expand_features
from .export import classify
from .grid import load_grid
from .model import dataset_signature, evaluate, load_model
from .sources import normalize_firms

KEY = ["longitude", "latitude", "acquired_utc", "satellite"]
COVERAGE_LIMIT = (
    "Dates nationales représentées dans les CSV, avant filtres. Hypothèse explicite : "
    "l'export national contient toutes les détections disponibles pour chacune de ces journées UTC. "
    "La confirmation de demande indique Tunisie, 01/06–31/10/2026, source jpss1-viirs-c2, "
    "sans fuseau ni bornes propres à chaque traitement. La complétude intrajournalière "
    "et les bornes exactes SP/NRT ne sont pas certifiées. Un jour sans point local n'est pas une lacune ; "
    "un jour absent du fichier national reste inconnu."
)


def timestamped(frame):
    frame = frame.copy()
    times = frame.acq_time.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(4)
    frame["acquired_utc"] = pd.to_datetime(frame.acq_date.astype(str) + " " + times,
                                           format="%Y-%m-%d %H%M", utc=True)
    return frame


def inspect_export(path, cfg, processing):
    path = Path(path)
    raw = pd.read_csv(path, dtype={"acq_time": str, "version": str})
    raw.columns = raw.columns.str.strip().str.lower()
    clean = normalize_firms(raw, cfg, processing=processing)
    raw = timestamped(raw)
    if not np.isfinite(raw[["latitude", "longitude"]].to_numpy()).all():
        raise ValueError("Coordonnées non finies dans l'export.")
    raw["date_cible"] = raw.acquired_utc.dt.tz_convert(cfg["timezone"]).dt.strftime("%Y-%m-%d")
    zones = {}
    for zone, (w, s, e, n) in cfg["zones"].items():
        spatial = raw[raw.longitude.between(w, e) & raw.latitude.between(s, n)]
        accepted = clean[clean.longitude.between(w, e) & clean.latitude.between(s, n)]
        zones[zone] = {"raw_points": len(spatial), "retained_points": len(accepted),
                       "first_detection_utc_date": spatial.acq_date.min() if len(spatial) else None,
                       "last_detection_utc_date": spatial.acq_date.max() if len(spatial) else None}
    days = set(raw.acquired_utc.dt.strftime("%Y-%m-%d"))
    report = {"file": path.name, "sha256": digest(path), "processing": processing,
              "rows": len(raw), "columns": list(raw.columns.drop(["acquired_utc", "date_cible"])),
              "useful_columns": [c for c in [*KEY[:-1], "acq_date", "acq_time", "satellite", "instrument", "confidence", "version", "type"] if c in raw],
              "satellites": raw.satellite.value_counts().to_dict(), "instruments": raw.instrument.value_counts().to_dict(),
              "versions": raw.version.value_counts().to_dict(), "confidence": raw.confidence.value_counts().to_dict(),
              "types": {str(k): int(v) for k, v in raw["type"].value_counts().items()} if "type" in raw else None,
              "type_filter_available": "type" in raw,
              "first_detection_utc": raw.acquired_utc.min().isoformat(), "last_detection_utc": raw.acquired_utc.max().isoformat(),
              "first_detection_utc_date": min(days), "last_detection_utc_date": max(days),
              "national_utc_dates_present": sorted(days),
              "national_dates_absent_between_detections": sorted(set(pd.date_range(min(days), max(days)).strftime("%Y-%m-%d")) - days),
              "raw_duplicate_keys": int(raw.duplicated(KEY).sum()), "retained_unique_national_points": len(clean),
              "coordinates_valid": True, "zones": zones}
    return raw, clean, days, report


def local_day_coverage(dates, standard_days, nrt_days, timezone):
    """Exiger tout l'intervalle local ; à Tunis un jour utilise deux dates UTC."""
    rows = []
    for day in pd.to_datetime(dates):
        local = pd.Timestamp(day).tz_localize(timezone)
        start = local.tz_convert("UTC")
        end = (local + pd.DateOffset(days=1)).tz_convert("UTC")
        needed = set(pd.date_range(start.normalize(), (end - pd.Timedelta(nanoseconds=1)).normalize(), freq="D").strftime("%Y-%m-%d"))
        standard = needed <= set(standard_days)
        combined = needed <= (set(standard_days) | set(nrt_days))
        rows.append({"date_cible": str(day.date()), "required_utc_dates": ",".join(sorted(needed)),
                     "standard_day": standard, "provisional_day": combined,
                     "status": "standard_conditionnel" if standard else "provisoire_sp_nrt_conditionnel" if combined else "inconnu"})
    return pd.DataFrame(rows)


def prefer_standard(raw_standard, raw_nrt, clean_standard, clean_nrt):
    """La science standard prévaut même si elle rejette un ancien point NRT."""
    keys = raw_standard[KEY].drop_duplicates()
    probe = raw_nrt[KEY].merge(keys.assign(in_standard=True), on=KEY, how="left")
    overlaps = int(probe.in_standard.eq(True).sum())
    nrt = clean_nrt.merge(keys.assign(in_standard=True), on=KEY, how="left")
    nrt = nrt[~nrt.in_standard.eq(True)].drop(columns="in_standard")
    standard = clean_standard.assign(processing="standard")
    nrt = nrt.assign(processing="nrt")
    return pd.concat([standard, nrt], ignore_index=True).drop_duplicates(KEY), overlaps


def assign_grid(points, grid, cfg):
    pieces = []
    for zone, (w, s, e, n) in cfg["zones"].items():
        subset = points[points.longitude.between(w, e) & points.latitude.between(s, n)].copy()
        subset["zone"] = zone
        pieces.append(subset)
    subset = pd.concat(pieces, ignore_index=True)
    geo = gpd.GeoDataFrame(subset, geometry=gpd.points_from_xy(subset.longitude, subset.latitude), crs=4326).to_crs(32632)
    joined = gpd.sjoin(geo, grid[["cell_id", "zone", "geometry"]].rename(columns={"zone": "grid_zone"}),
                      how="inner", predicate="intersects")
    joined = joined[joined.zone.eq(joined.grid_zone)].sort_values("cell_id")
    return pd.DataFrame(joined.drop(columns=["geometry", "index_right", "grid_zone"])).drop_duplicates(["zone", *KEY])


def attach_targets(features, detections, coverage, provisional=False):
    eligible_dates = coverage.loc[coverage.provisional_day if provisional else coverage.standard_day, "date_cible"]
    used = detections if provisional else detections[detections.processing.eq("standard")]
    positive = used[["cell_id", "date_cible"]].drop_duplicates().assign(target=1)
    frame = features.merge(positive, on=["cell_id", "date_cible"], how="left")
    mask = frame.date_cible.isin(eligible_dates)
    frame["target"] = frame.target.astype("Int8")
    frame.loc[mask, "target"] = frame.loc[mask, "target"].fillna(0)
    frame.loc[~mask, "target"] = pd.NA
    if frame.duplicated(["cell_id", "date_cible"]).any():
        raise ValueError("Maille-jour comptée deux fois.")
    return frame


def scope_metrics(frame, bundle, cfg):
    eligible = frame[frame.target.notna()]
    if eligible.empty:
        return {"n": 0, "rf": None, "baseline": None}
    y = eligible.target.astype(int)
    rf = evaluate(y, eligible.score_rf, bundle["threshold"], cfg["min_positive_evaluation"])
    baseline = evaluate(y, np.full(len(eligible), bundle["baseline_frequency"]), bundle["baseline_threshold"], cfg["min_positive_evaluation"])
    def counts(metrics):
        (tn, fp), (fn, tp) = metrics["confusion_matrix"]
        return {"true_positives": tp, "missed_positives": fn, "false_alerts": fp, "true_negatives": tn}
    return {"n": len(eligible), "first_local_date": eligible.date_cible.min(), "last_local_date": eligible.date_cible.max(),
            "local_days": int(eligible.date_cible.nunique()), "rf": {**rf, **counts(rf)}, "baseline": {**baseline, **counts(baseline)}}


def demo_comparison(detections, features, cfg, output):
    date = cfg["export_date"]
    observed = detections[detections.date_cible.eq(date)].copy()
    cells = observed.groupby(["cell_id", "zone"], as_index=False).agg(detections=("processing", "size"),
                                                                                processing=("processing", lambda x: ",".join(sorted(set(x)))))
    scores = features[features.date_cible.eq(date)][["cell_id", "score_rf", "classe_risque"]]
    cells = cells.merge(scores, on="cell_id", how="left")
    cells["retained_forest_cell"] = cells.score_rf.notna()
    # Comparer au fichier de carte existant ; on n'en modifie aucun attribut.
    map_path = cfg["output_dir"] / "GW_IA_RisqueFeu.geojson"
    props = pd.DataFrame([f["properties"] for f in read_json(map_path)["features"]])
    if set(props.date_cible) != {date}:
        raise ValueError("La carte locale n'a pas la date de démonstration configurée.")
    compare = scores.merge(props[["cell_id", "score_rf", "classe_risque"]], on="cell_id", suffixes=("", "_map"), validate="one_to_one")
    if len(compare) != len(scores) or not np.allclose(compare.score_rf, compare.score_rf_map, atol=1e-12, rtol=0) or not compare.classe_risque.eq(compare.classe_risque_map).all():
        raise ValueError("La carte locale et les prédictions du modèle figé diffèrent.")
    cells.to_csv(output / "mailles_observees_28_aout.csv", index=False)
    report = {"date_cible": date, "compared_to": str(map_path.name), "all_map_scores_and_classes_match": True, "zones": {}}
    for zone in cfg["zones"]:
        all_cells = cells[cells.zone.eq(zone)]
        retained = all_cells[all_cells.retained_forest_cell]
        report["zones"][zone] = {"retained_points": int(observed.zone.eq(zone).sum()),
            "detected_cells_all_grid": len(all_cells), "detected_cells_retained_forest": len(retained),
            "detected_cells_outside_forest_selection": len(all_cells) - len(retained),
            "classes_on_forest_cells": {name: int(retained.classe_risque.eq(name).sum()) for name in CLASSES}}
    return report, observed


def run_evaluation(cfg, archive, nrt):
    protected = {"model": cfg["data_dir"] / "models/random_forest.joblib", "validation": cfg["output_dir"] / "validation.json",
                 "map": cfg["output_dir"] / "GW_IA_RisqueFeu.geojson", "grid": cfg["data_dir"] / "processed/GW_IA_MaillesBoisees.geojson",
                 "historical_dataset": cfg["data_dir"] / "processed/dataset.csv.gz", "weather": cfg["data_dir"] / "processed/weather.csv"}
    before = {key: digest(path) for key, path in protected.items()}
    bundle = load_model(cfg)
    if bundle["test_years"] != [2026] or cfg["season_months"] != [6, 7, 8, 9, 10]:
        raise ValueError("Cette évaluation vise uniquement la saison juin–octobre 2026 configurée.")
    history = pd.read_csv(protected["historical_dataset"])
    reference = history[history.year.isin(bundle["train_years"] + bundle["validation_years"])]
    if dataset_signature(reference) != bundle["train_validation_sha256"]:
        raise ValueError("Le jeu train/validation ne correspond plus au modèle.")
    raw_sp, clean_sp, sp_days, inspect_sp = inspect_export(archive, cfg, "standard")
    raw_nrt, clean_nrt, nrt_days, inspect_nrt = inspect_export(nrt, cfg, "nrt")
    all_points, overlaps = prefer_standard(raw_sp, raw_nrt, clean_sp, clean_nrt)
    grid = load_grid(cfg)
    assigned = assign_grid(all_points, grid, cfg)
    features = expand_features(cfg)
    features = features[features.date_cible.dt.year.eq(2026)].copy()
    features["date_cible"] = features.date_cible.dt.strftime("%Y-%m-%d")
    if not (pd.to_datetime(features.date_cible) - pd.to_datetime(features.date_information)).eq(pd.Timedelta(days=1)).all():
        raise ValueError("Décalage J/J+1 invalide.")
    features["score_rf"] = bundle["model"].predict_proba(features[FEATURES])[:, 1]
    features["classe_risque"] = np.asarray(CLASSES)[classify(features.score_rf, bundle["risk_boundaries"])]
    dates = pd.date_range("2026-06-01", "2026-10-31")
    forest = load_grid(cfg, forest=True)
    if len(features) != len(dates) * len(forest):
        raise ValueError("Prédicteurs incomplets sur la saison test.")
    coverage = local_day_coverage(dates, sp_days, nrt_days, cfg["timezone"])
    standard = attach_targets(features, assigned, coverage)
    provisional = attach_targets(features, assigned, coverage, provisional=True)
    extension = provisional[~provisional.date_cible.isin(coverage.loc[coverage.standard_day, "date_cible"])]
    output = cfg["output_dir"] / "evaluation_863254"
    output.mkdir(parents=True, exist_ok=True)
    main = scope_metrics(standard, bundle, cfg)
    combined = scope_metrics(provisional, bundle, cfg)
    extra = scope_metrics(extension, bundle, cfg)
    per_zone = {zone: {"standard": scope_metrics(standard[standard.zone.eq(zone)], bundle, cfg),
                       "provisional": scope_metrics(provisional[provisional.zone.eq(zone)], bundle, cfg)} for zone in cfg["zones"]}
    demo, demo_points = demo_comparison(assigned, features, cfg, output)
    coverage.to_csv(output / "couverture_journaliere.csv", index=False)
    assigned.to_csv(output / "detections_retenues.csv", index=False)
    labels = standard.rename(columns={"target": "target_standard"}).merge(
        provisional[["cell_id", "date_cible", "target"]].rename(columns={"target": "target_provisoire"}), on=["cell_id", "date_cible"], validate="one_to_one")
    labels.to_csv(output / "scores_et_cibles_2026.csv.gz", index=False)
    write_json(output / "GW_IA_Observations_20260828.geojson", {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [r.longitude, r.latitude]},
         "properties": {"cell_id": r.cell_id, "zone": r.zone, "date_cible": r.date_cible, "processing": r.processing}}
        for r in demo_points.itertuples(index=False)]})
    report = {"request_id": "863254", "requested_local_period": [str(dates.min().date()), str(dates.max().date())],
        "timezone": cfg["timezone"], "coverage_basis": COVERAGE_LIMIT,
        "request_confirmation": {"provided_by": "utilisatrice, contenu du courriel NASA 863254",
            "requested_dates_as_stated": ["2026-06-01", "2026-10-31"], "country": "Tunisie",
            "source": "jpss1-viirs-c2", "timezone_stated": None, "processing_specific_bounds_stated": False},
        "standard_test_complete": bool(coverage.standard_day.all()),
        "provisional_test_complete": bool(coverage.provisional_day.all()),
        "metric_status": "conditionnel_export_national_complet_par_journee_representee",
        "expected_cell_days": len(features), "unknown_standard_cell_days": int(standard.target.isna().sum()),
        "unknown_provisional_cell_days": int(provisional.target.isna().sum()),
        "unknown_standard_dates": coverage.loc[~coverage.standard_day, "date_cible"].tolist(),
        "unknown_provisional_dates": coverage.loc[~coverage.provisional_day, "date_cible"].tolist(),
        "inspection": [inspect_sp, inspect_nrt], "cross_file_duplicate_raw_keys": overlaps,
        "assigned_points_after_filters": len(assigned),
        "standard": main, "provisional_cumulative": combined, "provisional_extension_only": extra,
        "per_zone": per_zone, "demo_28_august": demo,
        "fixed_threshold": bundle["threshold"], "fixed_risk_boundaries": bundle["risk_boundaries"],
        "baseline_frequency": bundle["baseline_frequency"], "baseline_threshold": bundle["baseline_threshold"],
        "protocol_limit_nrt": "Champ type absent du NRT : filtrage confiance identique, mais type végétation non vérifiable.",
        "protected_sha256_before": before}
    after = {key: digest(path) for key, path in protected.items()}
    if before != after:
        raise ValueError("Un fichier protégé a changé pendant l'évaluation.")
    report["protected_sha256_after"] = after
    report["protected_files_unchanged"] = True
    write_json(output / "resultats.json", report)
    write_json(cfg["output_dir"] / "test_final.json", {"years": [2026], "processing": "standard", "complete": bool(coverage.standard_day.all()),
                "coverage_basis": COVERAGE_LIMIT, "metric_status": report["metric_status"], **main})
    write_json(cfg["output_dir"] / "test_provisoire_2026.json", {"years": [2026], "processing": "SP+NRT provisoire",
                "complete": bool(coverage.provisional_day.all()), "coverage_basis": COVERAGE_LIMIT,
                "metric_status": report["metric_status"], **combined})
    for name, metrics in [("STANDARD PARTIEL CONDITIONNEL", main), ("SP+NRT PROVISOIRE CONDITIONNEL", combined), ("EXTENSION PROVISOIRE", extra)]:
        print(name, metrics)
    print("DEMONSTRATION", demo)
    return report
