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

Le catalogue CDSE a renvoyé 38 produits intersectant l’AOI dans les fenêtres initiales. Le bilan réel associe Sentinel-2C et Sentinel-2A sur la tuile 32SNE. Les deux empreintes couvrent l’AOI. La nébulosité indiquée concerne les tuiles entières.

| Période | Acquisition UTC | Identifiant CDSE | Nuages tuile | Actifs retenus |
|---|---|---|---:|---:|
| Avant | 25/08/2026 10:10:21 | `b761d42a-6f77-425b-8798-a11549a1950b` | 0,662436 % | ~66,49 Mo |
| Après | 03/09/2026 10:00:41 | `62a854a4-6b40-4aa8-9318-45f6a854e3e2` | 0,000069 % | ~58,55 Mo |

Les deux scènes ont été acquises et traitées depuis leurs SAFE locaux. L’audit a vérifié les huit empreintes SHA-256 des bandes B8A, B12, SCL et des XML. Les deux produits utilisent la baseline 05.12, un facteur de quantification 10 000 et un décalage BOA −1 000 pour les deux bandes spectrales. [Catalogue et téléchargement CDSE](https://documentation.dataspace.copernicus.eu/APIs/OData.html)

### Résultats du bilan dNBR

| Classe | Pixels | Superficie (ha) |
|---|---:|---:|
| Gain de végétation possible | 0 | 0,00 |
| Faible changement | 43 583 | 1 743,32 |
| Sévérité faible | 9 677 | 387,08 |
| Sévérité modérée faible | 10 315 | 412,60 |
| Sévérité modérée forte | 21 914 | 876,56 |
| Sévérité forte | 10 347 | 413,88 |
| **Total classé** | **95 836** | **3 833,44** |

La grille UTM 32N compte 96 138 centres de pixels dans l’AOI et 95 836 pixels valides aux deux dates, soit **99,685868 %**. Chaque pixel couvre 0,04 ha. La superficie avec dNBR ≥ 0,10 atteint **2 090,12 ha** et les deux classes les plus élevées totalisent **1 290,44 ha**. Les 3 562 géométries valides du GeoJSON WGS 84 totalisent 3 833,44 ha après reprojection en UTM. Leurs attributs, le CSV et le raster se réconcilient classe par classe. Rasteriser ces géométries sur la même grille redonne exactement la carte de sévérité. Les points chauds recouvrent en partie la trace spectrale, qui atteint les limites sud et ouest de l’AOI. La mesure reste limitée à la zone étudiée. Une attribution officielle de superficie brûlée requiert une validation indépendante.

Le polygone AOI mesure 3 848,22 ha en géodésique WGS 84 et 3 845,47 ha en UTM. La rasterisation donne 3 845,52 ha et l’exclusion de 302 pixels ramène la surface analysée à 3 833,44 ha. La valeur affichée dans Copernicus Browser dépend du polygone présenté et de sa méthode de mesure. L’affichage Browser n’a pas été relevé dans cette validation. [Copernicus Browser](https://documentation.dataspace.copernicus.eu/Applications/Browser.html)

Le minimum de dNBR est −0,089180. Les 6 690 valeurs négatives restent au-dessus du seuil −0,10, ce qui explique le zéro pour le gain possible. Le SCL après exclut 288 pixels d’ombre portée et 14 pixels non classés. Les tests de sensibilité, réalisés en mémoire, trouvent 289 pixels exclus avec dNBR ≥ 0,10, soit 11,56 ha de changement apparent. Les surfaces du tableau appliquent le masque d’origine. Les six PNG et les éléments chiffrés de cette vérification sont dans `outputs/burn/`.

## Alertes

Overpass a produit 60 localités surveillées, dont 51 à Jendouba nord et 9 à Bargou. La relecture des 107 points chauds FIRMS à Bargou a donné 25 paires avec deux villages, 14 à Aïn Boussaadia et 11 à Dhamen El Karoub. L’exécution initiale a simulé les 25 messages. Les villages proviennent d’une collecte OSM faite en décembre et représentent la base cartographique de la démonstration. Le GeoJSON des paires conserve les identifiants stables, la source, l’horodatage et la confiance. [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)

Le 3 décembre 2026 à 19 h 31, heure de Tunis, le notebook en mode `LIVE_DRY_RUN` a reçu une réponse régionale fraîche et vide pour sa fenêtre de 24 heures. Ce résultat couvre la requête et le moment observés. En test synthétique, une paire à 1 500 m a produit une simulation et le passage suivant a compté un doublon. Les tests à 2 000 et 2 001 m ont renvoyé zéro paire. [Flux Living Atlas VIIRS](https://www.arcgis.com/home/item.html?id=dece90af1a0242dcbf0ca36d30276aa3)

## Reproductibilité post-audit

Les trois chemins ont donné les mêmes détections sélectionnées, l’AOI, les grilles, le masque, les tableaux NBR/dNBR/classes, le CSV et le GeoJSON de sévérité. A a utilisé les trois commandes Python. B a exécuté 01 puis 02 dans un noyau Jupyter. C a répété 01 et 02 dans l’espace de B. L’empreinte canonique est `844f3c624771dadb2788e9b90372ec2ea016c90357af298ec94e7165fd81f912`. Dans l’état indexé précédemment audité, 01 écrivait un rectangle d’environ 8 090,26 ha. Le bilan donnait alors 2 440,48 ha au seuil dNBR ≥ 0,10. Le tampon canonique de 1 000 m remet cette mesure à 2 090,12 ha dans l’AOI projetée de 3 845,47 ha.

Dans une bande de 30 m autour de la limite de l’AOI, 470 pixels atteignent dNBR ≥ 0,10 et 257 sont dans les deux classes les plus élevées. Une emprise plus large et des observations indépendantes sont nécessaires pour établir l’étendue totale de l’événement. Le diagnostic SCL mesure la sensibilité de la paire, sans réviser la classification de référence.

Le rejeu depuis le jeu OSM figé a été lancé dans deux processus. Au premier, 25 paires et 25 simulations. Au second, 25 paires, 25 doublons et zéro nouvelle simulation. Les essais synthétiques ont produit 1, 1, 0 et 0 paire aux distances respectives de 1 500, 1 999, 2 000 et 2 001 m.

## Livraison et déploiement

Le paquet local de démonstration contient les GeoJSON, les définitions et les aperçus WGS 84 de `GW_PostFire_Severity` (3 562 polygones) et de `GW_PostFire_Villages` (60 points), avec une clé `gw_key` unique par couche. Les opérations restantes dans l’organisation SUP’COM sont le test SMTP, la publication, le partage au groupe et la validation du notebook hébergé avant planification. [Guide de démonstration](DEMONSTRATION_GUIDE.md) · [Guide ArcGIS](ARCGIS_DEPLOYMENT.md)
