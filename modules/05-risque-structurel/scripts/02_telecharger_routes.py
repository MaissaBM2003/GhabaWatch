"""Routes OSM (Overpass) des deux zones pilotes, marge de 2 km.

Sortie : data/risque-structurel/routes/routes_<zone>.geojson (EPSG:4326)
Données © contributeurs OpenStreetMap, licence ODbL. Dépendance : requests
"""
from pathlib import Path
import json
import time

import requests

SORTIE = Path(__file__).resolve().parents[3] / "data" / "risque-structurel" / "routes"
SERVEURS = ("https://overpass-api.de/api/interpreter",
            "https://overpass.private.coffee/api/interpreter")
ZONES = {  # sud, ouest, nord, est (ordre Overpass)
    "jendouba": (36.532, 8.527, 37.018, 9.073),
    "bargou": (35.932, 9.427, 36.218, 9.773),
}
TYPES = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|track"


def overpass(requete):
    erreur = None
    for essai in range(3):
        for url in SERVEURS:
            try:
                r = requests.post(url, data={"data": requete}, timeout=240,
                                  headers={"User-Agent": "osm-road-download/1.0"})
                r.raise_for_status()
                d = r.json()
                if "remark" in d:  # Overpass signale ainsi une réponse incomplète
                    raise ValueError(d["remark"])
                if not d["elements"]:
                    raise ValueError("réponse vide")
                return d
            except (requests.RequestException, ValueError) as e:
                erreur = e
                print(f"  {url} : {e}", flush=True)
        time.sleep(15 * (essai + 1))
    raise RuntimeError("Overpass indisponible") from erreur


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    for nom, bbox in ZONES.items():
        d = overpass(f'[out:json][timeout:180];way["highway"~"^({TYPES})(_link)?$"]'
                     f'({",".join(map(str, bbox))});out geom;')
        feats = [{"type": "Feature",
                  "properties": {"osm_id": w["id"], "highway": w["tags"]["highway"],
                                 "name": w["tags"].get("name")},
                  "geometry": {"type": "LineString",
                               "coordinates": [[p["lon"], p["lat"]] for p in w["geometry"]]}}
                 for w in d["elements"] if len(w.get("geometry", [])) > 1]
        (SORTIE / f"routes_{nom}.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False),
            encoding="utf-8")
        print(f"{nom} : {len(feats)} tronçons, données OSM du "
              f"{d['osm3s']['timestamp_osm_base']}", flush=True)


if __name__ == "__main__":
    main()
