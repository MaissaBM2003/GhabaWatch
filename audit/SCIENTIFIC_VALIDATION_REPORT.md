# Validation scientifique et géospatiale

## Référentiel des zones

Faute d’énoncé officiel, les rectangles de référence sont Jendouba nord `[8.55,36.55,9.05,37.00]` et Jebel Bargou `[9.45,35.95,9.75,36.20]`, dans l’ordre ouest, sud, est, nord. Ils sont identiques dans README racine, M04 `config.json`, M05 `03_carte_risque.py:24` et M06 `config/settings.yaml:8–9`. Le générateur M01 utilise dix sites à l’intérieur des secteurs. Le périmètre du formulaire en ligne et le fonctionnement de ses restrictions restent à vérifier. M02 sélectionne sept délégations administratives. Les polygones complets et les points de collecte météo ne garantissent pas une correspondance spatiale aux rectangles. M03 reste non évaluable. Les limites HDX couvrent des unités administratives. [Fiche OCHA/HDX](https://data.humdata.org/dataset/cod-ab-tun).

| Module | Contrôle spatial observable | Validité scientifique et limites |
|---|---|---|
| M01 | Geopoint et test CSV latitude/longitude. Sites dans les zones pilotes. | Le formulaire public et les contrôles terrain déterminent la fiabilité d’un incident validé. Les rapports fictifs ne constituent pas des observations. |
| M02 | Cellule 7. Calcul du centre de boîte englobante. Polygones ArcGIS préexistants. Cellule 13. Reconstruction des anneaux en MultiPolygon. | Un centre de boîte peut tomber hors de la zone ou en position non représentative. Vérifier SR, axes, trous multiples, identifiants stables et fuseau. La pondération empirique 30/30/20/20 produit un indice local de danger météo. Le code ne met pas en œuvre les composantes et conventions d’un FWI canadien complet. |
| M03 | Aucun fichier de réseau, d’accessibilité ou de route dans les références. | Temps, vitesses, coupures, capacité, emprise et fiabilité restent à mesurer. |
| M04 | Grille UTM 32N de 1 km, cellules de bord découpées, sortie EPSG:4326. Cible VIIRS par maille et jour local. | Une mesure météo par zone et par jour induit une forte dépendance entre cellules. Couverture archive et vraie absence de feu sont différentes. Voir analyse ML. |
| M05 | NDVI 10 m, blocs 3×3 vers 30 m, MNT bilinéaire, routes reprojetées et distance euclidienne, agrégation 500 m et sortie EPSG:4326. | Vérifier provenance du MNT, zéros, seuil végétal et bords. `01_telecharger_ndvi.py:76–88` fixe le décalage BOA à −1 000 et la quantification à 10 000, avec un plancher de réflectance à zéro. Vérifier l’adéquation pour chaque scène. Les poids 0,35/0,30/0,20/0,15 et la sensibilité ±10 % sont paramétriques. Aucun étalonnage indépendant trouvé. |
| M06 | WGS84 en entrée/sortie, distance et grille en EPSG:32632. Géométries et masques examinés sur les données réelles. | Mesure géométrique point chaud–point représentatif. Classes spectrales relatives et AOI définie pour le cas d’étude. Vérification instrumentale ci-dessous. |

## M06 A. FIRMS

`scripts.explore_firms` exécuté sur des copies des CSV originaux. NOAA-20 `fire_archive_J1V-C2_860488.csv` totalise 2 209 lignes et NOAA-21 `fire_archive_J2V-C2_860489.csv` en totalise 2 153. Total 4 362, aucun doublon exact retiré. Les tests vérifient également colonnes requises, dates/heures mal formées, coordonnées hors bornes et filtrage géographique. Le script normalise en UTC et valide instrument/satellite, FRP, type et confidence. Le tableau reproduit 143 (68+75) à Jendouba et 118 (41+77) à Bargou. Sur l’intervalle du 27 au 31 août 2026, le type 0 donne 107 détections de Bargou, dont 86 nominales, 10 élevées et 11 faibles. FRP maximal 118,59 MW. Des passages répétés et des satellites différents peuvent observer le même phénomène physique. L’archive s’arrête le 31 août. Le confinement signalé le 2 septembre motive l’acquisition du 3 septembre. [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/alerts/notes.php) · [Chronologie Mosaïque FM](https://www.mosaiquefm.net/mobile/fr/actualite-regional-tunisie/1528989/siliana-l-incendie-du-mont-bargou-sous-controle).

Le script génère une enveloppe convexe des positions, tamponnée à 1 000 m en UTM 32N, puis intersectée avec le rectangle de Bargou. Emprise géographique `[9.61754648,36.03955588,9.69262563,36.11320325]`. Son aire projetée est 3 845,47 ha et son aire géodésique calculée est 3 848,22 ha. Les deux servent à distinguer conventions et précision.

## M06 B. Sentinel-2

| Phase | Scène L2A, 20 m | UUID CDSE du manifeste | Horodatage UTC et métadonnées |
|---|---|---|---|
| Avant | Sentinel-2C, T32SNE, `S2C_MSIL2A_20260825T101021_N0512_R022_T32SNE_20260825T154616.SAFE` | `b761d42a-6f77-425b-8798-a11549a1950b` | 2026-08-25 10:10:21.025Z |
| Après | Sentinel-2A, T32SNE, `S2A_MSIL2A_20260903T100041_N0512_R122_T32SNE_20260903T181758.SAFE` | `62a854a4-6b40-4aa8-9318-45f6a854e3e2` | 2026-09-03 10:00:41.024Z |

Les deux répertoires SAFE locaux contiennent B8A, B12, SCL et `MTD_MSIL2A.xml`. Quatre SHA-256 par scène ont concordé avec leurs manifestes. Les six bandes sont en EPSG:32632 et ont 5 490 × 5 490 pixels. Baseline 05.12, quantification 10 000, offsets BOA B8A et B12 de −1 000. La requête OData du produit avant a confirmé identifiant, nom, date et disponibilité. Deux lectures via le shell ont échoué pour le produit après. Les deux identités, fichiers et empreintes ont été contrôlés localement. Aucune imagerie n’a été téléchargée. [Spécification Copernicus](https://sentinels.copernicus.eu/documents/d/sentinel/sentinel-2-products-specification-document-15_1) · [Calibration L2A](https://sentinels.copernicus.eu/en/web/sentinel/-/copernicus-sentinel-2-major-products-upgrade-upcoming).

## M06 C. NBR, dNBR et sensibilité

Le code calcule `NBR = (B8A − B12) / (B8A + B12)` en réflectance BOA, puis `dNBR = NBR_avant − NBR_après`. Le prétraitement travaille en `float32`. La division NBR est en `float64` avec un dénominateur supérieur à `1e-8`. NBR et dNBR sont exportés en `float32`. Le pipeline élimine les DN nuls et les valeurs non finies, applique `(DN + offset) / quantification`, conserve SCL 4 et 5 et élimine les autres classes avant interpolation et de nouveau sur la grille cible. SCL se reprojette au plus proche, les réflectances en bilinéaire. Les zones de division par zéro ou non communes sont masquées. Les classes incluent les bornes inférieures `−0,10, 0,10, 0,27, 0,44, 0,66`. Le code 0 correspond à nodata dans le raster classé. [USGS Burn Severity Glossary](https://burnseverity.cr.usgs.gov/glossary) · [Copernicus SCL](https://sentiwiki.copernicus.eu/web/s2-processing).

| Indicateur recalculé, AOI du script | Résultat |
|---|---:|
| Grille | 408 × 339 |
| Pixels dans l’AOI | 96 138 |
| Valides communs | 95 836 |
| Invalides communs | 302 |
| Couverture valide | 99,685868 % |
| Aire d’un pixel | 0,04 ha |
| Aire rasterisée de l’AOI | 3 845,52 ha |
| Aire classée | 3 833,44 ha |
| dNBR ≥ 0,10 | 2 090,12 ha |
| Modérée forte + forte | 1 290,44 ha |
| Polygones GeoJSON | 3 562 |
| Pixels différents après rasterisation du vecteur | 0 |

| Classe | Pixels | Hectares | Polygones |
|---|---:|---:|---:|
| Gain possible | 0 | 0,00 | 0 |
| Faible changement | 43 583 | 1 743,32 | 198 |
| Faible | 9 677 | 387,08 | 878 |
| Modérée faible | 10 315 | 412,60 | 1 455 |
| Modérée forte | 21 914 | 876,56 | 589 |
| Forte | 10 347 | 413,88 | 442 |

`burn_validation.json` reproduit à l’identique. Empreintes identiques pour `dnbr.tif`, `burn_severity.tif` et `burn_statistics.csv`. L’aire projetée des polygones est concordante à la précision numérique. La réadmission diagnostique de SCL 2 récupère 288 pixels (dont 11,00 ha au seuil 0,10), celle de SCL 7 récupère 14 pixels (0,56 ha). Les pixels déjà valides restent inchangés. Au voisinage de 30 m de la limite de l’AOI, on compte 470 pixels des classes ≥3, dont 257 des classes ≥5. La cicatrice atteint le bord et le bilan peut omettre des secteurs. En l’absence de polygone officiel ou d’observations indépendantes, 2 090,12 ha signifie **estimation de changement spectral dans l’AOI**. Les seuils nécessitent une calibration locale et des contrôles saisonniers et topographiques avant une interprétation de sévérité écologique. [Méthodes MTBS](https://www.mtbs.gov/mapping-methods).

### Écart lors de la chaîne de notebooks

Le notebook 01 de `HEAD` et celui d’`origin/main` délèguent l’emprise à `explore_firms`. Le notebook **indexé** recalcule les mêmes comptes de détections en dupliquant les filtres. Sa cellule 14 applique un rectangle marge 0,01° arrondi, sans intersection métrique, puis écrit `ghabawatch_bargou_aoi.geojson`. Exécution sans modification des cellules sur une copie isolée. AOI rectangle 8 090,26 ha (+4 244,79 ha projetés). En rejouant 02 sur ces mêmes scènes, on obtient 202 254 pixels dans l’AOI, 201 691 valides, 8 067,64 ha classés, 2 440,48 ha au seuil, 1 464,72 ha en modérée forte + forte et 4 282 polygones. Le seuil retenu fait ainsi apparaître 350,36 ha supplémentaires. Les chiffres documentés sont reproductibles sous l’AOI du script. Le sens scientifique change quand la démo remplace l’AOI. Une empreinte et un seul producteur d’AOI sont requis avant de déclarer la chaîne reproductible.

## M06 D. Alertes et précision

Le cache Overpass du 3 décembre 2026, `timestamp_osm_base=18:35:39Z`, contient 65 objets. Déduplication, validation, filtrage village/hamlet et point représentatif donnent 60 points, 51 à Jendouba et 9 à Bargou. L’export manuel redonne 46 points. Le rejeu de Bargou reproduit 25 paires, 14 pour Aïn Boussaadia et 11 pour Dhamen El Karoub, distance UTM de 793,27 m à 1 990,43 m. Le contrôle géodésique WGS84 sur les 25 paires donne un écart absolu maximum de 0,72 m et conserve ces 25 paires sous 2 km. Le seuil algorithmique est métrique UTM. L’empreinte VIIRS, les incertitudes de position et la représentation ponctuelle du village limitent la portée de cette précision numérique. Les pairs désignent des anomalies proches de localités à la date observée. [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/map2/) · [OSM et attribution](https://www.openstreetmap.org/copyright).

## M04. Validation du modèle

`dataset.py:11–72` dérive les variables météo à J et les décale pour la cible J+1. Le modèle combine fraction arborée WorldCover, météo quotidienne ERA5, pluie cumulée et durée sèche. Les mailles retenues dépassent le seuil de fraction arborée de 0,20. Les détections NOAA-20 standard type végétation, confiance nominale/haute, sont rapportées au jour local, agrégées puis dédupliquées par maille-jour. L’absence de couverture FIRMS écarte un jour-zone avant de créer des zéros. Une observation négative signifie zéro détection observée dans la fenêtre couverte. Les lacunes météo rejettent les vecteurs incomplets. Les jours occultés peuvent encore induire des négatifs bruités.

`dataset.py:76` sépare entraînement 2022–2024, validation 2025 et test 2026. Aucun partage aléatoire des lignes. Les mailles, conditions météo et épisodes régionaux restent corrélés. Le code ne bloque pas la validation par zone ou épisode. `model.py:63–115` entraîne Random Forest (150 arbres, profondeur 14, seed 42, `balanced_subsample`), choisit le seuil sur 2025 et conserve modèle `joblib`, empreinte de préparation et une signature des données. Aucun balayage systématique d’hyperparamètres documenté. Le test final vérifie la signature et refuse de calculer lorsque 2026 est vide. Les exports datés indiquent un score relatif et des classes de quantiles de la validation.

| Résultat sur données réelles versionné par M04, validation 2025 | Random Forest | Baseline fréquence |
|---|---:|---:|
| Mailles-jours / positifs | 233 325 / 21 | 233 325 / 21 |
| Positifs correctement retrouvés | 2 | 21 |
| Faux positifs | 797 | 233 304 |
| Precision | 0,002503 | 0,000090 |
| Recall | 0,095238 | 1,000000 |
| F1 | 0,004878 | 0,000180 |
| Average precision | 0,000333 | 0,000090 |
| Brier | 0,000489 | 0,000090 |

Source `origin/hadil:modules/risque_ia/docs/verification_reelle.json`. Ces métriques proviennent du protocole publié par l’équipe, pas d’un nouvel entraînement réel. Le code gère les métriques indéfinies et exporte des données de fiabilité. L’accuracy serait dominée par la classe majoritaire. La ROC-AUC seule masquerait le faible rendement en faux positifs et sa valeur n’est pas attestée dans le bilan cité. L’average precision résume la courbe précision-rappel, dont la convention d’intégration doit être explicite si une PR-AUC est ajoutée. Les valeurs de fiabilité et de Brier favorisent ici la prudence. Une 2026 tenue à l’écart et des blocs spatio-événementiels, un intervalle d’incertitude et une calibration indépendante restent nécessaires pour une évaluation décisionnelle.
