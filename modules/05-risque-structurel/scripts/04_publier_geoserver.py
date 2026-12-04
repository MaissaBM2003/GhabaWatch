"""Publie GW_risque_structurel.gpkg en WFS sur le GeoServer local (secours).

Prérequis : `docker compose up -d` dans ../geoserver. Dépendance : requests
"""
from pathlib import Path
import time

import requests

MODULE = Path(__file__).resolve().parents[1]
GPKG = MODULE.parents[1] / "data" / "risque-structurel" / "resultats" / "GW_risque_structurel.gpkg"
URL = "http://localhost:8085/geoserver"
ENV = dict(l.split("=", 1) for l in (MODULE / "geoserver" / ".env").read_text().splitlines() if "=" in l)

s = requests.Session()
s.auth = ("admin", ENV["GEOSERVER_ADMIN_PASSWORD"].strip())
for _ in range(60):
    try:
        if s.get(f"{URL}/rest/about/version.json", timeout=5).ok:
            break
    except requests.RequestException:
        pass
    time.sleep(3)
else:
    raise SystemExit("GeoServer ne répond pas (ou mot de passe incorrect)")

if s.get(f"{URL}/rest/workspaces/gw.json").status_code == 404:
    s.post(f"{URL}/rest/workspaces", json={"workspace": {"name": "gw"}}).raise_for_status()
r = s.put(f"{URL}/rest/workspaces/gw/datastores/risque/file.gpkg?configure=all&update=overwrite",
          data=GPKG.read_bytes(), headers={"Content-Type": "application/geopackage+sqlite3"})
print(r.status_code, r.text[:300])
r.raise_for_status()
w = requests.get(f"{URL}/gw/wfs", params={
    "service": "WFS", "version": "2.0.0", "request": "GetFeature",
    "typeNames": "gw:GW_risque_structurel", "resultType": "hits"}, timeout=60)
print(w.status_code, w.text[:600])
