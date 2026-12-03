from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             precision_recall_curve)

from .common import FEATURES, digest, write_json
from .dataset import partitions


def dataset_signature(rows):
    import hashlib
    ordered = rows.sort_values(["cell_id", "date_cible"])
    return hashlib.sha256(ordered.to_csv(index=False, float_format="%.12g").encode()).hexdigest()


def evaluate(y, scores, threshold, minimum=20):
    y, scores = np.asarray(y), np.asarray(scores)
    if not len(y) or not np.isfinite(scores).all() or ((scores < 0) | (scores > 1)).any():
        raise ValueError("Évaluation vide ou scores invalides.")
    tn, fp, fn, tp = confusion_matrix(y, scores >= threshold, labels=[0, 1]).ravel()
    positives = int(y.sum())
    calibration = []
    for left, right in zip(np.linspace(0, 1, 11)[:-1], np.linspace(0, 1, 11)[1:]):
        mask = (scores >= left) & ((scores < right) if right < 1 else (scores <= right))
        if mask.any():
            calibration.append({"score_min": float(left), "score_max": float(right), "n": int(mask.sum()),
                                "positives": int(y[mask].sum()), "mean_score": float(scores[mask].mean()),
                                "observed_frequency": float(y[mask].mean())})
    return {"n": len(y), "positives": positives, "threshold": float(threshold),
            "precision": float(tp / (tp + fp)) if tp + fp else None,
            "recall": float(tp / (tp + fn)) if tp + fn else None,
            "f1": float(2 * tp / (2 * tp + fp + fn)) if positives else None,
            "average_precision": float(average_precision_score(y, scores)) if positives else None,
            "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
            "confusion_order": "lignes observé [0,1], colonnes prédit [0,1]",
            "brier": float(brier_score_loss(y, scores)), "reliability_bins": calibration,
            "rare_events": positives < minimum,
            "probability_interpretation": "Score de prototype ; tableau de fiabilité descriptif, sans preuve de calibration hors échantillon.",
            "limitations": "Null = métrique indéfinie. Maille-jours dépendants ; plusieurs positifs peuvent représenter le même incendie."}


def best_threshold(y, scores):
    if np.unique(y).size < 2:
        raise ValueError("Validation : deux classes nécessaires pour choisir le seuil et les paramètres.")
    precision, recall, thresholds = precision_recall_curve(y, scores)
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-15)
    # À F1 égal, privilégier le seuil le plus élevé.
    index = np.flatnonzero(np.isclose(f1, f1.max()))[-1]
    return float(thresholds[index]), float(f1[index])


def fingerprint(cfg):
    keys = ["tree_fraction_min", "rain_threshold_mm", "dry_spell_lookback_days", "timezone",
            "weather_points", "weather_model", "zones", "firms_product", "firms_satellite", "season_months"]
    return {**{key: cfg[key] for key in keys},
            "forest_sha256": digest(cfg["data_dir"] / "processed" / "GW_IA_MaillesBoisees.geojson")}


def train(cfg):
    rows = pd.read_csv(cfg["data_dir"] / "processed" / "dataset.csv.gz")
    print(rows.groupby(["year", "zone"]).target.agg(["size", "sum"]).to_string())
    parts = partitions(rows, cfg, require_test=False)
    training, validation = parts["train"], parts["validation"]
    if training.target.nunique() < 2:
        raise ValueError("Apprentissage impossible : aucun contraste positif/négatif dans l'entraînement.")
    if validation.target.nunique() < 2:
        raise ValueError("Validation sans deux classes : seuil et paramètres non sélectionnables. Compléter les données ou revoir explicitement les dates.")
    best, candidates = None, []
    for leaf in [5, 25]:
        model = RandomForestClassifier(n_estimators=cfg["n_estimators"], min_samples_leaf=leaf,
                    max_depth=14, max_features="sqrt", class_weight="balanced_subsample",
                    random_state=cfg["random_seed"], n_jobs=-1)
        model.fit(training[FEATURES], training.target)
        model.n_jobs = 1  # Somme des arbres déterministe à la prédiction (arrondi parallèle évité).
        scores = model.predict_proba(validation[FEATURES])[:, 1]
        threshold, f1 = best_threshold(validation.target, scores)
        ap = float(average_precision_score(validation.target, scores))
        candidates.append({"min_samples_leaf": leaf, "validation_ap": ap, "validation_f1": f1, "threshold": threshold})
        if best is None or (ap, f1) > best[0]:
            best = ((ap, f1), model, threshold, scores, leaf)
    _, model, threshold, scores, leaf = best
    # Les nombreux zéros restent dans la classe faible : éviter 0 classé « très élevé ».
    positive_scores = scores[scores > 0]
    if not len(positive_scores):
        raise ValueError("Tous les scores de validation sont nuls : classement en cinq classes non justifiable.")
    boundaries = np.quantile(positive_scores, [0.2, 0.4, 0.6, 0.8]).tolist()
    legend_method = "Quantiles 20/40/60/80 % des scores strictement positifs de validation ; zéro reste faible."
    if len(set(boundaries)) < 4:
        boundaries = np.linspace(0, float(scores.max()), 6)[1:-1].tolist()
        legend_method = "Scores positifs trop discrets : quatre coupures équidistantes entre zéro et le maximum de validation."
    frequency = float(training.target.mean())
    baseline_threshold, _ = best_threshold(validation.target, np.full(len(validation), frequency))
    bundle = {"model": model, "features": FEATURES, "threshold": threshold,
              "risk_boundaries": boundaries, "baseline_frequency": frequency,
              "legend_method": legend_method,
              "baseline_threshold": baseline_threshold, "preprocessing": fingerprint(cfg),
              "train_years": cfg["train_years"], "validation_years": cfg["validation_years"],
              "test_years": cfg["test_years"], "dataset_sha256": digest(cfg["data_dir"] / "processed" / "dataset.csv.gz")}
    bundle["train_validation_sha256"] = dataset_signature(pd.concat([training, validation]))
    model_path = cfg["data_dir"] / "models" / "random_forest.joblib"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_path)
    report = {"selection": "AP validation puis F1 validation ; seuil maximisant F1 validation",
              "candidates": candidates, "chosen_leaf": leaf,
              "rf": evaluate(validation.target, scores, threshold, cfg["min_positive_evaluation"]),
              "baseline": evaluate(validation.target, np.full(len(validation), frequency), baseline_threshold),
              "risk_boundaries": boundaries, "repeated_boundaries": len(set(boundaries)) < 4,
              "classes": legend_method,
              "feature_importance": dict(zip(FEATURES, model.feature_importances_.tolist())),
              "test_used_for_selection": False, "test_cell_days_available": len(parts["test"])}
    write_json(cfg["output_dir"] / "validation.json", report)
    print(f"Modèle enregistré. AP validation={report['rf']['average_precision']:.6f}. Test non évalué.")


def load_model(cfg):
    # Charger uniquement le modèle créé localement par ce module (joblib exécute du code).
    bundle = joblib.load(cfg["data_dir"] / "models" / "random_forest.joblib")
    if bundle["preprocessing"] != fingerprint(cfg):
        raise ValueError("Configuration ou grille modifiée depuis l'entraînement. Restaurer la configuration du modèle ou réentraîner.")
    return bundle


def test_final(cfg):
    bundle = load_model(cfg)
    rows = pd.read_csv(cfg["data_dir"] / "processed" / "dataset.csv.gz")
    test = rows[rows.year.isin(bundle["test_years"])]
    if test.empty:
        raise ValueError("Aucun jour test couvert par FIRMS. Importer l'archive 2026, puis reconstruire dataset. Aucun résultat de test calculé.")
    # Autoriser l'ajout ultérieur du test réservé, sans modifier train/validation ni réentraîner.
    reference = rows[rows.year.isin(bundle["train_years"] + bundle["validation_years"])].sort_values(["cell_id", "date_cible"])
    if dataset_signature(reference) != bundle["train_validation_sha256"]:
        raise ValueError("Les données train/validation ont changé depuis l'entraînement ; test refusé.")
    report = {"years": bundle["test_years"], "rf": evaluate(test.target, bundle["model"].predict_proba(test[FEATURES])[:, 1], bundle["threshold"], cfg["min_positive_evaluation"]),
              "baseline": evaluate(test.target, np.full(len(test), bundle["baseline_frequency"]), bundle["baseline_threshold"])}
    write_json(cfg["output_dir"] / "test_final.json", report)
    print(report)
