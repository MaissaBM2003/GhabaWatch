from __future__ import annotations

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
from shapely.geometry import mapping

from .common import CLASSES, COLORS, FEATURES, read_json, write_json
from .dataset import expand_features
from .grid import load_grid, zone_polygon
from .model import load_model

FIELDS = ["cell_id", "zone", "date_cible", "pct_arbore", "score_rf", "indice_risque", "classe_risque"]


def classify(scores, boundaries):
    return np.searchsorted(boundaries, np.asarray(scores), side="right")


def validate_geojson(path, expected=None):
    doc = read_json(path)
    if doc.get("type") != "FeatureCollection" or not doc.get("features"):
        raise ValueError("GeoJSON polygonal vide ou invalide.")
    ids = []
    from shapely.geometry import shape
    for feature in doc["features"]:
        props, geom = feature["properties"], shape(feature["geometry"])
        if set(props) != set(FIELDS) or geom.geom_type not in ("Polygon", "MultiPolygon") or not geom.is_valid:
            raise ValueError("Schéma ou géométrie invalide.")
        if not (0 <= props["score_rf"] <= 1 and 0 <= props["indice_risque"] <= 100 and 0 <= props["pct_arbore"] <= 100):
            raise ValueError("Bornes invalides.")
        if props["classe_risque"] not in CLASSES or geom.is_empty:
            raise ValueError("Classe ou géométrie invalide.")
        w, s, e, n = geom.bounds
        if not (-180 <= w <= e <= 180 and -90 <= s <= n <= 90):
            raise ValueError("Coordonnées WGS84 invalides.")
        ids.append(props["cell_id"])
    if len(ids) != len(set(ids)) or (expected is not None and len(ids) != expected):
        raise ValueError("Identifiants dupliqués ou nombre de mailles incorrect.")
    return len(ids)


def plot_map(grid, cfg, path, title, classes=None):
    fig, axes = plt.subplots(1, len(cfg["zones"]), figsize=(13, 7), squeeze=False)
    for ax, zone in zip(axes[0], cfg["zones"]):
        subset = grid[grid.zone.eq(zone)]
        gpd.GeoSeries([zone_polygon(cfg["zones"][zone])], crs=32632).boundary.plot(ax=ax, color="#333333", linewidth=0.8)
        if classes is not None:
            for index, color in enumerate(COLORS):
                group = subset[subset.classe_risque.eq(CLASSES[index])]
                if not group.empty:
                    group.plot(ax=ax, color=color, linewidth=0)
        elif not subset.empty:
            subset.plot(ax=ax, column="tree_fraction", cmap="Greens", vmin=0, vmax=1, legend=True)
        ax.set_title(zone.replace("_", " ").title())
        ax.set_xlabel("Est UTM 32N (m)")
        ax.set_ylabel("Nord (m)")
        ax.ticklabel_format(style="plain", useOffset=False)
        ax.tick_params(labelsize=8)
        ax.set_aspect("equal")
    fig.suptitle(title, fontsize=14)
    if classes is not None:
        fig.legend(handles=[Patch(color=c, label=l) for c, l in zip(COLORS, CLASSES)], loc="lower center", ncol=5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    fig.savefig(path, dpi=180)
    plt.close(fig)


def export_date(cfg, date=None):
    date = date or cfg["export_date"]
    timestamp = pd.Timestamp(date)
    bundle = load_model(cfg)
    if timestamp.year not in bundle["test_years"] or timestamp.month not in cfg["season_months"]:
        raise ValueError("Choisir une date de la saison test configurée.")
    grid = load_grid(cfg, forest=True)
    features = expand_features(cfg, date)
    if set(features.cell_id) != set(grid.cell_id) or features.duplicated("cell_id").any():
        raise ValueError("Météo de J manquante pour certaines mailles : export refusé.")
    features["score_rf"] = bundle["model"].predict_proba(features[FEATURES])[:, 1]
    if not np.isfinite(features.score_rf).all():
        raise ValueError("Scores non finis.")
    features["classe_risque"] = np.asarray(CLASSES)[classify(features.score_rf, bundle["risk_boundaries"])]
    features["indice_risque"] = features.score_rf.mul(100).round(2)
    features["pct_arbore"] = features.tree_fraction.mul(100).round(2)
    features["date_cible"] = date
    layer = grid[["cell_id", "geometry"]].merge(features[FIELDS], on="cell_id").to_crs(4326)
    path = cfg["output_dir"] / "GW_IA_RisqueFeu.geojson"
    # JSON strict RFC 7946 : aucun NaN ni membre CRS historique.
    write_json(path, {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": mapping(row.geometry),
         "properties": {field: getattr(row, field) for field in FIELDS}}
        for row in layer.itertuples(index=False)]})
    validate_geojson(path, len(grid))
    plot_map(layer.to_crs(32632), cfg, cfg["output_dir"] / "GW_IA_RisqueFeu.png",
             f"Simulation historique — cible {date} — score RF (prototype)", classes=True)
    write_json(cfg["output_dir"] / "risk_legend.json", {
        "date_cible": date, "information_max_date": str((timestamp - pd.Timedelta(days=1)).date()),
        "boundaries_score": bundle["risk_boundaries"], "interval_rule": "[borne basse, borne haute[ ; dernière classe inclut 1",
        "method": bundle["legend_method"],
        "classes": CLASSES, "colors": COLORS, "interpretation": "Classes du prototype fixées sur validation, pas des probabilités d'incendie calibrées."})
    # Les observations sont lues seulement après la prédiction et exportées dans un autre fichier.
    observations = pd.read_csv(cfg["data_dir"] / "processed" / "firms_detections.csv")
    observations = observations[observations.date_cible.eq(date)]
    coverage = pd.read_csv(cfg["data_dir"] / "processed" / "firms_coverage.csv")
    available = sorted(coverage.loc[coverage.date_cible.eq(date), "zone"].tolist())
    obs_features = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [r.longitude, r.latitude]},
                     "properties": {"cell_id": r.cell_id, "zone": r.zone, "date_cible": date}}
                    for r in observations.itertuples(index=False)]
    write_json(cfg["output_dir"] / "GW_IA_Observations.geojson", {"type": "FeatureCollection", "features": obs_features})
    write_json(cfg["output_dir"] / "observations_status.json", {"date_cible": date, "covered_zones": available,
               "count": len(observations), "warning": "Un fichier vide ne signifie pas zéro détection si la zone n'est pas couverte."})
    print(f"Export local validé : {path} ({len(layer)} mailles). Aucune publication ArcGIS.")
