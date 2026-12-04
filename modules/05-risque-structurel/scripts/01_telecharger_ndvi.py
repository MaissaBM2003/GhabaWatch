"""NDVI médian Sentinel-2 L2A (mai-juin 2026) pour les deux zones pilotes.

Lit uniquement l'emprise utile sur Microsoft Planetary Computer (sans compte).
Sorties EPSG:32632, 10 m, dans data/risque-structurel/s2/ :
  ndvi_<zone>.tif      NDVI médian (nodata -9999)
  ndvi_<zone>_nobs.tif nombre de dates valides par pixel
Dépendances : rasterio, numpy, requests
"""
from pathlib import Path
import math
import time

import numpy as np
import rasterio
import requests
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds

API = "https://planetarycomputer.microsoft.com/api"
SORTIE = Path(__file__).resolve().parents[3] / "data" / "risque-structurel" / "s2"
CRS = "EPSG:32632"
RES = 10
NODATA = -9999.0
SCL_OK = (4, 5, 6, 7)  # végétation, sol nu, eau, non classé ; le reste est masqué
ZONES = {  # emprise avec marge de 2 km : ouest, sud, est, nord
    "jendouba": {"bbox": (8.527, 36.532, 9.073, 37.018), "orbite": 22,
                 "tuiles": ("32SMF", "32SMG", "32SNF", "32SNG"),
                 "dates": ("2026-05-02", "2026-05-22", "2026-06-18", "2026-06-28")},
    "bargou": {"bbox": (9.427, 35.932, 9.773, 36.218), "orbite": 122,
               "tuiles": ("32SNE", "32SNF"),
               "dates": ("2026-05-19", "2026-05-24", "2026-06-18", "2026-06-28")},
}
GDAL = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5",
            GDAL_HTTP_RETRY_DELAY="3", GDAL_HTTP_TIMEOUT="120")


def get_json(method, url, **kw):
    for essai in range(5):
        try:
            r = requests.request(method, url, timeout=60, **kw)
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if essai == 4:
                raise
            time.sleep(3 * (essai + 1))


def chercher(zone, date):
    d = get_json("POST", f"{API}/stac/v1/search", json={
        "collections": ["sentinel-2-l2a"], "bbox": list(zone["bbox"]), "limit": 50,
        "datetime": f"{date}T00:00:00Z/{date}T23:59:59Z",
        "query": {"sat:relative_orbit": {"eq": zone["orbite"]}}})
    items = {}
    for it in sorted(d["features"], key=lambda f: f["id"]):  # garde le traitement le plus récent
        p = it["properties"]
        if p["s2:mgrs_tile"] in zone["tuiles"]:
            if float(p["s2:processing_baseline"]) < 4:
                raise ValueError(f"Décalage -1000 non applicable : {it['id']}")
            items[p["s2:mgrs_tile"]] = it
    manquantes = set(zone["tuiles"]) - set(items)
    if manquantes:
        raise RuntimeError(f"{date} : tuiles manquantes {manquantes}")
    return items.values()


def lire(item, bande, grille, resampling, jeton):
    with rasterio.open(item["assets"][bande]["href"] + "?" + jeton) as src:
        with WarpedVRT(src, crs=CRS, resampling=resampling, src_nodata=0, nodata=0,
                       **grille) as vrt:
            return vrt.read(1)


def ndvi_date(zone, date, grille, jeton):
    sortie = np.full((grille["height"], grille["width"]), np.nan, "float32")
    for it in chercher(zone, date):
        b4 = lire(it, "B04", grille, Resampling.nearest, jeton).astype("float32")
        b8 = lire(it, "B08", grille, Resampling.nearest, jeton).astype("float32")
        scl = lire(it, "SCL", grille, Resampling.nearest, jeton)
        ok = (b4 > 0) & (b8 > 0) & np.isin(scl, SCL_OK)
        # Décalage -1000 (traitement >= 04.00) ; réflectance plancher à 0
        r = np.maximum(b4 - 1000, 0) / 10000
        n = np.maximum(b8 - 1000, 0) / 10000
        ok &= (n + r) > 0.005
        v = np.divide(n - r, n + r, out=np.full_like(r, np.nan), where=ok)
        a_remplir = np.isnan(sortie) & ok
        sortie[a_remplir] = v[a_remplir]
    return sortie


def ecrire(nom, a, transform, nodata):
    with rasterio.open(SORTIE / nom, "w", driver="GTiff", height=a.shape[0], width=a.shape[1],
                       count=1, dtype=a.dtype, crs=CRS, transform=transform, nodata=nodata,
                       compress="deflate", tiled=True) as dst:
        dst.write(a, 1)


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    for nom, zone in ZONES.items():
        o, s, e, n = transform_bounds("EPSG:4326", CRS, *zone["bbox"], densify_pts=21)
        o, s = math.floor(o / 30) * 30, math.floor(s / 30) * 30  # aligné sur une grille de 30 m
        e, n = math.ceil(e / 30) * 30, math.ceil(n / 30) * 30
        grille = dict(transform=from_origin(o, n, RES, RES),
                      width=int((e - o) / RES), height=int((n - s) / RES))
        pile = []
        for date in zone["dates"]:
            jeton = get_json("GET", f"{API}/sas/v1/token/sentinel-2-l2a")["token"]
            with rasterio.Env(**GDAL):
                a = ndvi_date(zone, date, grille, jeton)
            pile.append(a)
            print(f"{nom} {date} : {np.isfinite(a).mean():.1%} valides, "
                  f"médiane {np.nanmedian(a):.3f}", flush=True)
        pile = np.stack(pile)
        nobs = np.isfinite(pile).sum(0).astype("uint8")
        med = np.full(nobs.shape, NODATA, "float32")
        for i in range(0, med.shape[0], 500):  # par blocs pour limiter la mémoire
            m = np.ma.median(np.ma.masked_invalid(pile[:, i:i + 500]), axis=0)
            med[i:i + 500] = m.filled(NODATA)
        ecrire(f"ndvi_{nom}.tif", med, grille["transform"], NODATA)
        ecrire(f"ndvi_{nom}_nobs.tif", nobs, grille["transform"], None)
        v = med[med != NODATA]
        print(f"{nom} : {med.shape}, {v.size / med.size:.2%} couverts, "
              f"min {v.min():.2f} moy {v.mean():.2f} max {v.max():.2f}; "
              f"nobs {np.bincount(nobs.ravel(), minlength=5)}", flush=True)


if __name__ == "__main__":
    main()
