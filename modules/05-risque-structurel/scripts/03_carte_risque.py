"""Carte de risque structurel : superposition pondérée, sensibilité, grille 500 m.

Calcul en EPSG:32632 à 30 m, livraison en EPSG:4326.
Entrées : data/risque-structurel/{mnt,s2,routes}. Sorties : .../resultats
Dépendances : rasterio, numpy, scipy, geopandas
"""
from pathlib import Path
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.transform import array_bounds
from rasterio.warp import Resampling, calculate_default_transform, reproject
from rasterio.warp import transform as transformer
from scipy.ndimage import distance_transform_edt
from shapely.geometry import box

BASE = Path(__file__).resolve().parents[3] / "data" / "risque-structurel"
SORTIE = BASE / "resultats"
CRS, RES, CELLULE = "EPSG:32632", 30, 500
ZONES = {"jendouba": (8.55, 36.55, 9.05, 37.00), "bargou": (9.45, 35.95, 9.75, 36.20)}
POIDS = {"ndvi": 0.35, "pente": 0.30, "route": 0.20, "expo": 0.15}
BORNES = [1.8, 2.6, 3.4, 4.2]  # intervalles égaux sur l'échelle 1-5, communs aux deux zones
NDVI_MIN = 0.10  # en dessous : eau, sol nu -> exclu
PLAT = 2.0  # degrés : exposition sans effet
LIBELLES = {1: "Très faible", 2: "Faible", 3: "Moyen", 4: "Élevé", 5: "Très élevé"}
OCTANTS = np.array(["N", "NE", "E", "SE", "S", "SO", "O", "NO"])
SCORE_OCTANT = np.array([1, 2, 3, 4, 5, 5, 4, 2])  # même ordre


def pente_exposition(z, res):
    """Pente (degrés) et azimut de la descente (0 = nord, 90 = est), méthode de Horn."""
    p = np.pad(z, 1, mode="edge")
    a, b, c = p[:-2, :-2], p[:-2, 1:-1], p[:-2, 2:]
    d, f = p[1:-1, :-2], p[1:-1, 2:]
    g, h, i = p[2:, :-2], p[2:, 1:-1], p[2:, 2:]
    dzdx = ((c + 2 * f + i) - (a + 2 * d + g)) / (8 * res)  # vers l'est
    dzdy = ((a + 2 * b + c) - (g + 2 * h + i)) / (8 * res)  # vers le nord
    pente = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
    azimut = np.degrees(np.arctan2(-dzdx, -dzdy)) % 360
    return pente, azimut


def octant(az):
    return (((az + 22.5) % 360) // 45).astype(int)


def classer(score):
    # arrondi : un score pile sur une borne ne doit pas dépendre du bruit flottant
    return np.digitize(np.round(score, 6), BORNES) + 1


def charger_ndvi(nom):
    """NDVI 10 m moyenné par blocs 3x3 vers la grille de 30 m."""
    with rasterio.open(BASE / "s2" / f"ndvi_{nom}.tif") as src:
        a = src.read(1, masked=True).filled(np.nan)
        t = src.transform
    h, l = a.shape[0] // 3, a.shape[1] // 3
    blocs = a.reshape(h, 3, l, 3).transpose(0, 2, 1, 3).reshape(h, l, 9)
    n = np.isfinite(blocs).sum(2)
    ndvi = np.where(n >= 5, np.nansum(blocs, 2) / np.maximum(n, 1), np.nan)
    return ndvi.astype("float32"), rasterio.Affine(RES, 0, t.c, 0, -RES, t.f)


def charger_mnt(forme, transform):
    z = np.full(forme, np.nan, "float32")
    for f in sorted((BASE / "mnt").glob("*.tif")):
        with rasterio.open(f) as src:
            t = np.full(forme, np.nan, "float32")
            # bilinéaire ; les bords de tuile sont comblés par la tuile voisine
            reproject(rasterio.band(src, 1), t, dst_transform=transform, dst_crs=CRS,
                      dst_nodata=np.nan, resampling=Resampling.bilinear)
        z = np.where(np.isnan(z), t, z)
    if np.isnan(z).any():
        raise ValueError(f"MNT incomplet : {np.isnan(z).sum()} pixels")
    return z


def ecrire(nom, a, transform, nodata, crs=CRS):
    with rasterio.open(SORTIE / nom, "w", driver="GTiff", height=a.shape[0], width=a.shape[1],
                       count=1, dtype=a.dtype, crs=crs, transform=transform, nodata=nodata,
                       compress="deflate", tiled=True) as d:
        d.write(a, 1)


def ecrire_4326(nom, a, transform):
    h, l = a.shape
    t, w, hh = calculate_default_transform(CRS, "EPSG:4326", l, h, *array_bounds(h, l, transform))
    out = np.zeros((hh, w), "uint8")
    reproject(a, out, src_transform=transform, src_crs=CRS, dst_transform=t, dst_crs="EPSG:4326",
              src_nodata=0, dst_nodata=0, resampling=Resampling.nearest)
    ecrire(nom, out, t, 0, "EPSG:4326")


def traiter(nom, bbox):
    ndvi, t = charger_ndvi(nom)
    z = charger_mnt(ndvi.shape, t)
    pente, az = pente_exposition(z, RES)
    routes = gpd.read_file(BASE / "routes" / f"routes_{nom}.geojson").to_crs(CRS)
    r = rasterize(((g, 1) for g in routes.geometry), out_shape=ndvi.shape, transform=t,
                  all_touched=True, dtype="uint8")
    dist = distance_transform_edt(r == 0) * RES

    oct_ = octant(az)
    s = {"ndvi": np.digitize(ndvi, [0.2, 0.35, 0.5, 0.65]) + 1,
         "pente": np.digitize(pente, [5, 10, 20, 30]) + 1,
         "route": 5 - np.digitize(dist, [200, 500, 1000, 2000]),
         "expo": np.where(pente < PLAT, 1, SCORE_OCTANT[oct_])}
    h, l = ndvi.shape
    cc, ll = np.meshgrid(np.arange(l), np.arange(h))
    x, y = t.c + (cc + .5) * RES, t.f - (ll + .5) * RES
    lon, lat = (np.array(v).reshape(h, l) for v in
                transformer(CRS, "EPSG:4326", x.ravel(), y.ravel()))
    zone = (lon >= bbox[0]) & (lon <= bbox[2]) & (lat >= bbox[1]) & (lat <= bbox[3])
    ok = zone & np.isfinite(ndvi) & (np.nan_to_num(ndvi, nan=-1) >= NDVI_MIN) & (z != 0)
    score = sum(POIDS[k] * s[k] for k in POIDS)
    classe = np.where(ok, classer(score), 0).astype("uint8")
    ecrire(f"score_{nom}_30m.tif", np.where(ok, score, -9999).astype("float32"), t, -9999)
    ecrire(f"classe_{nom}_30m.tif", classe, t, 0)
    ecrire_4326(f"classe_{nom}_4326.tif", classe, t)
    print(f"{nom} : {zone.sum()} px, exclus {(zone & ~ok).sum() / zone.sum():.1%}; "
          f"classes 30 m % {[round(100 * (classe[ok] == k).mean(), 1) for k in LIBELLES]}; "
          f"score {score[ok].min():.2f}-{score[ok].max():.2f}")

    df = pd.DataFrame({"i": (x[zone] // CELLULE).astype(int), "j": (y[zone] // CELLULE).astype(int),
                       "ok": ok[zone], "pente": pente[zone], "ndvi": ndvi[zone],
                       "dist_route": dist[zone],
                       "ox": np.where(pente >= PLAT, np.sin(np.radians(az)), 0)[zone],
                       "oy": np.where(pente >= PLAT, np.cos(np.radians(az)), 0)[zone],
                       "plat": (pente < PLAT)[zone],
                       **{f"s_{k}": v[zone] for k, v in s.items()}})
    total = df.groupby(["i", "j"]).size()
    g = df[df.ok].groupby(["i", "j"]).mean()
    n = df[df.ok].groupby(["i", "j"]).size()
    g["part_valid"] = n / total.reindex(g.index)
    # au moins la moitié de la cellule exploitable, et pas une simple bordure
    g = g[(g.part_valid >= 0.5) & (n >= 0.25 * (CELLULE / RES) ** 2)].reset_index()
    az_m = np.degrees(np.arctan2(g.ox, g.oy)) % 360
    g["exposition"] = np.where(g.plat > 0.5, "Plat", OCTANTS[octant(az_m.to_numpy())])
    g["zone"] = nom
    geo = [box(i * CELLULE, j * CELLULE, (i + 1) * CELLULE, (j + 1) * CELLULE)
           for i, j in zip(g.i, g.j)]
    g = gpd.GeoDataFrame(g, geometry=geo, crs=CRS).to_crs("EPSG:4326")
    g["geometry"] = g.geometry.intersection(box(*bbox))
    return g[~g.geometry.is_empty], {k: v[ok] for k, v in s.items()}


def sensibilite(valeurs, etiquette):
    base = classer(sum(POIDS[k] * valeurs[k] for k in POIDS))
    lignes = []
    for k in POIDS:
        for d in (-0.1, 0.1):
            p = dict(POIDS)
            p[k] *= 1 + d
            tot = sum(p.values())
            c = classer(sum(p[q] / tot * valeurs[q] for q in p))
            lignes.append({"niveau": etiquette, "facteur": k, "variation": f"{d:+.0%}",
                           "pct_change_classe": round(100 * (c != base).mean(), 2),
                           "ecart_max_classes": int(np.abs(c - base).max())})
    return lignes


def main():
    SORTIE.mkdir(exist_ok=True)
    grilles, pix = [], []
    for nom, bbox in ZONES.items():
        g, s = traiter(nom, bbox)
        grilles.append(g)
        pix.append(s)
    g = pd.concat(grilles, ignore_index=True)
    g["score"] = sum(POIDS[k] * g[f"s_{k}"] for k in POIDS)
    g["classe"] = classer(g.score).astype(int)
    g["libelle"] = g.classe.map(LIBELLES)
    sens = sensibilite({k: np.concatenate([p[k] for p in pix]) for k in POIDS}, "30 m")
    sens += sensibilite({k: g[f"s_{k}"].to_numpy() for k in POIDS}, "500 m")
    pd.DataFrame(sens).to_csv(SORTIE / "sensibilite.csv", index=False)
    print(pd.DataFrame(sens).to_string())

    champs = ["zone", "pente", "exposition", "ndvi", "dist_route", "s_pente", "s_expo", "s_ndvi",
              "s_route", "score", "classe", "libelle", "part_valid", "geometry"]
    g = g[champs].round({"pente": 1, "ndvi": 3, "dist_route": 0, "s_pente": 2, "s_expo": 2,
                         "s_ndvi": 2, "s_route": 2, "score": 2, "part_valid": 2})
    nom = "GW_risque_structurel"
    g.to_file(SORTIE / f"{nom}.gpkg", layer=nom, driver="GPKG")
    g.to_file(SORTIE / f"{nom}.shp", encoding="utf-8")
    with zipfile.ZipFile(SORTIE / f"{nom}.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        for ext in ("shp", "shx", "dbf", "prj", "cpg"):
            f = SORTIE / f"{nom}.{ext}"
            zf.write(f, f.name)
            f.unlink()
    print(g.groupby("zone").classe.value_counts().unstack())
    print(len(g), "cellules;", g.geometry.geom_type.unique(), "valides", g.is_valid.all(),
          "NaN", g.drop(columns="geometry").isna().sum().sum())


if __name__ == "__main__":
    main()
