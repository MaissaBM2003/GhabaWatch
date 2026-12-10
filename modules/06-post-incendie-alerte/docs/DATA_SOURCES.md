# Sources et provenance

| Source | Période et contenu | Lieu local |
|---|---|---|
| NASA FIRMS VIIRS NOAA-20 | 1er juin au 31 août 2026, 2 209 lignes | `raw/firms/fire_archive_J1V-C2_860488.csv` |
| NASA FIRMS VIIRS NOAA-21 | Même fenêtre, 2 153 lignes | `raw/firms/fire_archive_J2V-C2_860489.csv` |
| Copernicus Sentinel-2 L2A | Avant du 10 au 26 août et après du 1er au 15 septembre 2026 | `processed/sentinel2_candidates.csv`, puis `raw/sentinel2/fire_01/` |
| OpenStreetMap | Cache Overpass du 3 décembre 2026 et export manuel distinct | `raw/osm/` et `demo/villages_historical.geojson` |
| Esri ArcGIS Living Atlas, VIIRS | Flux satellite proche du temps réel, fenêtre régionale de 24 h | `raw/viirs_live/latest_success.json` |

Les chemins sont relatifs à `data/06-post-incendie-alerte/`. L’inventaire `firms_source_inventory.csv` contient les empreintes SHA-256, périodes, nombres de lignes et portraits de complétude. L’extrait NOAA-20 860483 est exclu pour éviter le recouvrement. Aucun extrait FIRMS couvrant septembre n’était disponible pour établir une continuité des observations après le 31 août.

## Instantané historique OSM

Le cache automatique contient la requête exacte et une base OSM datée du 3 décembre 2026 à 18:35:39 UTC. Le fichier cache a été écrit à 18:37:12 UTC. La requête sélectionne les nœuds, chemins et relations de type village ou hameau sur les deux boîtes tamponnées de 2 km. Elle a renvoyé 65 objets, soit 50 nœuds et 15 chemins. Après validation, déduplication et découpage par point représentatif, 46 nœuds et 14 chemins donnent 60 points (51 Jendouba, 9 Bargou). [Manifeste OSM](../demo/villages_historical.manifest.json)

L’export Overpass Turbo porte le 3 décembre à 17:51:49 UTC. Il contient 46 nœuds, dont 30 villages et 16 hameaux. Ses 46 identifiants sont aussi dans le jeu automatique. Les différences sont 14 chemins supplémentaires à Jendouba. Le fichier manuel ne fournit ni sa requête ni ses emprises d’extraction. Il convient pour un repli explicitement sélectionné. Le calcul historique de référence charge l’instantané figé et vérifie sa somme SHA-256.

Pour reproduire la normalisation à partir du cache original, lancer `python -m scripts.historical_villages <cache.json> <nouveau-dossier>/villages_historical.geojson`. La destination doit être nouvelle. Conserver l’attribution et comparer le manifeste avant d’adopter toute nouvelle version.

## Références

- NASA FIRMS. VIIRS Collection 2 science quality, NOAA-20 et NOAA-21. Remerciements au système LANCE FIRMS de la NASA, exploité par NASA EOSDIS. [Archives FIRMS](https://firms.modaps.eosdis.nasa.gov/download/) · [Remerciements FIRMS](https://firms.modaps.eosdis.nasa.gov/acknowledgements/)
- Copernicus. Sentinel-2 MSI L2A, réflectance de surface et SCL à 20 m. Mention à associer aux cartes dérivées « Contient des données Copernicus Sentinel-2 modifiées (2026) ». [Produits SentiWiki](https://sentiwiki.copernicus.eu/web/s2-products) · [API OData](https://documentation.dataspace.copernicus.eu/APIs/OData.html)
- © OpenStreetMap contributors. Données sous licence ODbL. Afficher cette attribution sur les cartes et avec le GeoJSON redistribué. [Attribution et licence](https://www.openstreetmap.org/copyright) · [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API)
- Esri, ArcGIS Living Atlas of the World, Satellite (VIIRS) Thermal Hotspots and Fire Activity. [Fiche de la couche](https://www.arcgis.com/home/item.html?id=dece90af1a0242dcbf0ca36d30276aa3) · [Schéma REST](https://services9.arcgis.com/RHVPKKiFTONKtxq3/ArcGIS/rest/services/Satellite_VIIRS_Thermal_Hotspots_and_Fire_Activity/FeatureServer/0?f=pjson)
- Chronologie indépendante. Tunis Afrique Presse rapporte la poursuite de l’incendie le 1er septembre et Mosaïque FM rapporte son confinement le 2 septembre à l’aube avec maintien des opérations de refroidissement. [TAP](https://www.tap.info.tn/ar/ويب-سيت-أخر-الأخبار-Portal-Top-Slide/20538035-سليانة-تواصل-جهود) · [Mosaïque FM](https://www.mosaiquefm.net/mobile/fr/actualite-regional-tunisie/1528989/siliana-l-incendie-du-mont-bargou-sous-controle)
- USGS et USDA Forest Service, définition du dNBR et terminologie de sévérité. [Burn Severity Portal](https://burnseverity.cr.usgs.gov/glossary)
