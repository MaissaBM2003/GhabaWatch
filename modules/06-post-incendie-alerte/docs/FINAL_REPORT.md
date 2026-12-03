# Rapport final · GhabaWatch, module 06

## Données historiques

Le traitement reproductible a lu les 2 209 lignes de NOAA-20 et les 2 153 lignes de NOAA-21. Les deux fichiers réunissent 4 362 détections et aucun doublon exact après normalisation. Les champs analysés ne comportent aucune valeur manquante dans les deux fichiers fournis.

| Zone | NOAA-20 | NOAA-21 | Total |
|---|---:|---:|---:|
| Jendouba nord | 68 | 75 | 143 |
| Jebel Bargou | 41 | 77 | 118 |

Du 27 au 31 août 2026, la sélection Bargou comprend 107 détections de type 0, dont 86 nominales, 10 élevées et 11 faibles. Le centre moyen est 36,075154° N, 9,648433° E. La FRP médiane est 14,33 MW et le maximum est 118,59 MW. L’AOI tamponnée reste dans la zone officielle et son emprise WGS 84 est [9,617546 E, 36,039556 N, 9,692626 E, 36,113203 N]. Le 31 août correspond à la limite de la série fournie. Tunis Afrique Presse rapporte une progression du feu le 1er septembre. Mosaïque FM rapporte son confinement le 2 septembre, avec des foyers encore en refroidissement. La date exacte d’extinction reste inconnue. [TAP, 1er septembre](https://www.tap.info.tn/ar/ويب-سيت-أخر-الأخبار-Portal-Top-Slide/20538035-سليانة-تواصل-جهود) · [Mosaïque FM, 2 septembre](https://www.mosaiquefm.net/mobile/fr/actualite-regional-tunisie/1528989/siliana-l-incendie-du-mont-bargou-sous-controle)

Les exports `firms_pilot_zones.csv`, `firms_zone_summary.csv`, `firms_source_inventory.csv`, `ghabawatch_bargou_2026_08_27_31.csv`, `ghabawatch_bargou_aoi.geojson`, `bargou_event_metadata.json` et `bargou_hotspots.png` sont sous `data/06-post-incendie-alerte/processed/`.

## Comparaison Sentinel-2

Le catalogue CDSE a renvoyé 38 produits intersectant l’AOI dans les fenêtres initiales, dont 20 avant et 18 dans la fenêtre de septembre. Les scènes des 1er et 2 septembre sont exclues de la sélection post-incendie d’après la chronologie indépendante. La paire préliminaire associe Sentinel-2C et Sentinel-2A sur la tuile 32SNE. Les deux empreintes couvrent l’AOI. La nébulosité indiquée concerne les tuiles entières.

| Période | Acquisition UTC | Identifiant CDSE | Nuages tuile | Actifs retenus |
|---|---|---|---:|---:|
| Avant | 25/08/2026 10:10:21 | `b761d42a-6f77-425b-8798-a11549a1950b` | 0,662436 % | ~66,49 Mo |
| Après | 03/09/2026 10:00:41 | `62a854a4-6b40-4aa8-9318-45f6a854e3e2` | 0,000069 % | ~58,55 Mo |

L’inventaire public confirme B8A, B12, SCL à 20 m et `MTD_MSIL2A.xml` pour chaque produit. Les actifs font 125 040 740 octets au total. Les produits entiers totaliseraient environ 2,21 Go selon le catalogue. Les autres candidats et empreintes sont disponibles dans `sentinel2_candidates.csv`. L’accès CDSE authentifié est requis pour éprouver le téléchargement, comparer la couverture SCL locale et interpréter une éventuelle trace brûlée. Le notebook 02 a produit ses cartes et statistiques à partir de rasters synthétiques dans son dossier de validation. Aucune superficie de brûlis réel n’a été estimée. [Catalogue et téléchargement CDSE](https://documentation.dataspace.copernicus.eu/APIs/OData.html)

## Alertes

Overpass a produit 60 localités surveillées, dont 51 à Jendouba nord et 9 à Bargou. La relecture des 107 points chauds FIRMS à Bargou a donné 25 paires avec deux villages, 14 à Aïn Boussaadia et 11 à Dhamen El Karoub. L’exécution initiale a simulé les 25 messages. Les villages proviennent d’une collecte OSM faite en décembre et représentent la base cartographique de la démonstration. Le GeoJSON des paires conserve les identifiants stables, la source, l’horodatage et la confiance. [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)

Le 3 décembre 2026 à 19 h 31, heure de Tunis, le notebook en mode `LIVE_DRY_RUN` a reçu une réponse régionale fraîche et vide pour sa fenêtre de 24 heures. Ce résultat couvre la requête et le moment observés. En test synthétique, une paire à 1 500 m a produit une simulation et le passage suivant a compté un doublon. Les tests à 2 000 et 2 001 m ont renvoyé zéro paire. [Flux Living Atlas VIIRS](https://www.arcgis.com/home/item.html?id=dece90af1a0242dcbf0ca36d30276aa3)

## Livraison et déploiement

Les trois notebooks, les commandes PowerShell, les tests, les diagrammes et le plan de soutenance sont livrés dans le module 06. Les aperçus ArcGIS ont été exécutés sur les couches produites. Restent à valider dans l’organisation SUP’COM le téléchargement CDSE authentifié, l’analyse effective de la paire, le fournisseur de courriel, la publication dans le groupe et l’exécution planifiée. Les commandes, points de vérification et exigences d’accès figurent dans le [README](../README.md), le [guide de démonstration](DEMONSTRATION_GUIDE.md) et le [guide ArcGIS](ARCGIS_DEPLOYMENT.md).
