# Sources et provenance

| Source | Période et contenu | Lieu local |
|---|---|---|
| NASA FIRMS VIIRS NOAA-20 | 1er juin au 31 août 2026, 2 209 lignes | `raw/firms/fire_archive_J1V-C2_860488.csv` |
| NASA FIRMS VIIRS NOAA-21 | Même fenêtre, 2 153 lignes | `raw/firms/fire_archive_J2V-C2_860489.csv` |
| Copernicus Sentinel-2 L2A | Avant du 10 au 26 août et après du 1er au 15 septembre 2026 | `processed/sentinel2_candidates.csv`, puis `raw/sentinel2/fire_01/` |
| OpenStreetMap | Export Turbo fourni de 46 objets et requête Overpass du 3 décembre 2026 | `raw/osm/` et `processed/villages.geojson` |
| Esri ArcGIS Living Atlas, VIIRS | Flux satellite proche du temps réel, fenêtre régionale de 24 h | `raw/viirs_live/latest_success.json` |

Les chemins sont relatifs à `data/06-post-incendie-alerte/`. L’inventaire `firms_source_inventory.csv` contient les empreintes SHA-256, périodes, nombres de lignes et portraits de complétude. L’extrait NOAA-20 860483 est exclu pour éviter le recouvrement. Aucun extrait FIRMS couvrant septembre n’était disponible pour établir une continuité des observations après le 31 août.

## Références

- NASA FIRMS. VIIRS Collection 2 science quality, NOAA-20 et NOAA-21. Remerciements au système LANCE FIRMS de la NASA, exploité par NASA EOSDIS. [Archives FIRMS](https://firms.modaps.eosdis.nasa.gov/download/) · [Remerciements FIRMS](https://firms.modaps.eosdis.nasa.gov/acknowledgements/)
- Copernicus. Sentinel-2 MSI L2A, réflectance de surface et SCL à 20 m. Mention à associer aux cartes dérivées « Contient des données Copernicus Sentinel-2 modifiées (2026) ». [Produits SentiWiki](https://sentiwiki.copernicus.eu/web/s2-products) · [API OData](https://documentation.dataspace.copernicus.eu/APIs/OData.html)
- © OpenStreetMap contributors. Données sous licence ODbL. Afficher cette attribution sur les cartes et avec le GeoJSON redistribué. [Attribution et licence](https://www.openstreetmap.org/copyright) · [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API)
- Esri, ArcGIS Living Atlas of the World, Satellite (VIIRS) Thermal Hotspots and Fire Activity. [Fiche de la couche](https://www.arcgis.com/home/item.html?id=dece90af1a0242dcbf0ca36d30276aa3) · [Schéma REST](https://services9.arcgis.com/RHVPKKiFTONKtxq3/ArcGIS/rest/services/Satellite_VIIRS_Thermal_Hotspots_and_Fire_Activity/FeatureServer/0?f=pjson)
- Chronologie indépendante. Tunis Afrique Presse rapporte la poursuite de l’incendie le 1er septembre et Mosaïque FM rapporte son confinement le 2 septembre à l’aube avec maintien des opérations de refroidissement. [TAP](https://www.tap.info.tn/ar/ويب-سيت-أخر-الأخبار-Portal-Top-Slide/20538035-سليانة-تواصل-جهود) · [Mosaïque FM](https://www.mosaiquefm.net/mobile/fr/actualite-regional-tunisie/1528989/siliana-l-incendie-du-mont-bargou-sous-controle)
- USGS et USDA Forest Service, définition du dNBR et terminologie de sévérité. [Burn Severity Portal](https://burnseverity.cr.usgs.gov/glossary)
