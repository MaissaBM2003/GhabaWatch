# GhabaWatch — Risque IA, contribution de Hadil Karous

Ce module CPU répond à la question : **pour un jour cible de la saison 2026, quelles mailles boisées ont les scores les plus élevés à partir des données jusqu'à la veille ?** Il produit une simulation historique à J+1. Il ne publie rien dans ArcGIS Online, n'envoie aucune alerte et ne dépend d'aucun fichier d'un autre membre.

Le bilan des exécutions réelles et les limites sont dans [docs/BILAN.md](docs/BILAN.md). Le notebook [notebooks/01_demonstration.ipynb](notebooks/01_demonstration.ipynb) présente les sorties réelles disponibles et explique les étapes manquantes sans les inventer.

## Installation Windows / PowerShell

Depuis la racine du dépôt, utiliser **CPython 3.11 à 3.13** (pas le Python MSYS2). L'environnement dédié évite de modifier les dépendances communes et celles du module 06.

```powershell
git switch hadil
py -3.13 -m venv .venv-ia
$py = (Resolve-Path ./.venv-ia/Scripts/python.exe).Path
& $py -m pip install -r modules/risque_ia/requirements.txt
& $py -m pip check
Set-Location modules/risque_ia
```

Si le lanceur `py` est indisponible, la machine de développement possède cet interpréteur :

```powershell
& "$env:LOCALAPPDATA/Programs/Python/Python313/python.exe" -m venv .venv-ia
```

Cette commande de remplacement s'exécute à la racine, avant l'affectation de `$py`. Aucune activation PowerShell ni modification de stratégie d'exécution n'est nécessaire. L'environnement et les sorties sont ignorés par Git. `requirements.lock.txt` capture les versions exactes effectivement vérifiées sur Windows avec Python 3.13.1 ; `requirements.txt` fournit les contraintes d'installation.

## Préparer ses propres données

Toutes les commandes suivantes s'exécutent depuis `modules/risque_ia`, avec `$py` défini comme ci-dessus.

```powershell
& $py -m risque_ia grid
& $py -m risque_ia worldcover
& $py -m risque_ia weather
& $py -m risque_ia firms
& $py -m risque_ia dataset
& $py -m risque_ia status
```

Les téléchargements indépendants `worldcover`, `weather` et `firms` peuvent être relancés séparément. Les fichiers bruts sont dans `../../data/risque_ia/raw/` ; `processed/` contient les couches et tables calculées, `models/` le modèle local. Les rapports et PNG sont dans `outputs/`. Aucune source synthétique n'est utilisée par ces commandes. L'exécution des tests utilise exclusivement `outputs/pytest-temp/`.

`config.json` centralise les dates, mois (juin–octobre), seuil forestier, points météo, satellite, paramètres CPU, chemins et date de démonstration. Pour un autre fichier : `& $py -m risque_ia --config ./config-autre.json grid`. Les chemins sont relatifs au fichier de configuration. Après modification des paramètres de préparation ou de la grille, reconstruire les produits et réentraîner ; le modèle refuse une configuration incompatible. La seule modification de la date d'export ne nécessite pas de réentraînement.

### Grille et WorldCover

Les emprises sont exactement celles du brief : Jendouba `[8.55,36.55,9.05,37.00]` et Bargou `[9.45,35.95,9.75,36.20]`. Les limites WGS84 sont densifiées avant projection. Les carrés sont alignés sur les multiples de 1 000 m en **EPSG:32632**, puis intersectés avec l'emprise. Les mailles du bord sont plus petites ; leur aire figure dans la grille complète. Un identifiant combine zone, UTM 32N et indices kilométriques est/nord, indépendamment de l'ordre des traitements. Les échanges GeoJSON sont en **EPSG:4326**, longitude puis latitude.

[ESA WorldCover 2021 v200](https://esa-worldcover.org/en/data-access) : téléchargement par fenêtres COG des tuiles `N36E006`, `N36E009` et `N33E009`, mosaïque puis reprojection au plus proche voisin en UTM à 10 m. La proportion est le nombre de centres de pixels valides de **classe 10** divisé par le nombre de centres de pixels valides dans la maille. C'est une approximation surfacique à 10 m ; la classe arborée n'est pas un inventaire forestier. Le couvert 2021 est maintenu constant sur toutes les saisons, malgré d'éventuels changements réels. Les mailles sans centre de pixel ou avec moins de 99 % de pixels valides sont exclues plutôt que considérées sans arbres. `tree_fraction_min=0.20` retient au moins 20 % de couvert. `outputs/forest_counts.json` donne les effectifs et exclusions par zone. Les petites mailles de bord peuvent être moins stables.

Si le serveur COG est inaccessible, télécharger les trois GeoTIFF depuis le [visualiseur WorldCover](https://viewer.esa-worldcover.org/worldcover/), onglet téléchargement, millésime 2021. Les noms officiels sont `ESA_WorldCover_10m_2021_v200_<TUILE>_Map.tif`. Pour un repli local dans QGIS : mosaïquer les tuiles, reprojeter en EPSG:32632 à 10 m au plus proche voisin avec NoData=0, découper en conservant une marge autour de chaque emprise et enregistrer dans `../../data/risque_ia/raw/worldcover/jendouba_nord_utm10m.tif` et `jebel_bargou_utm10m.tif`. Reprendre le calcul des proportions avec :

```powershell
& $py -c "from risque_ia.common import load_config; from risque_ia.sources import forest_cover; forest_cover(load_config())"
& $py -m risque_ia preview-cover
```

### FIRMS : archive cohérente, disponibilité explicite

Le téléchargement automatique utilise les [archives annuelles publiques NASA par pays](https://firms.modaps.eosdis.nasa.gov/country/), série **VIIRS NOAA-20 / JPSS-1 Standard Processing**, pays Tunisie, puis découpe les deux emprises. NOAA-20 est choisi pour garder le même satellite depuis 2022. Le catalogue public est conservé avec sa provenance. Une année absente du catalogue n'est jamais convertie en zéro détection. Les années 2022–2025 sont proposées par le catalogue consulté ; 2026 exige actuellement un export d'archive distinct. Aucun secret n'est requis pour les résumés annuels publics.

Filtres : instrument VIIRS, satellite N20, confiance nominale `n` ou haute `h`, exclusion de `l`, type 0 (végétation) lorsque cette colonne existe. Un export sans `type` reste accepté, avec la limite d'un filtrage moins spécifique. Les CSV d'autres satellites et les lignes portant une version NRT/RT sont refusés. Les doublons exacts position–date/heure–satellite sont éliminés ; plusieurs passages distincts restent plusieurs observations mais produisent une seule cible positive par maille-jour. Les coordonnées sont rattachées à la grille complète ; un point sur une frontière est attribué une seule fois à l'identifiant le plus petit. Les dates et heures FIRMS UTC sont converties en **Africa/Tunis** avant de définir les cibles journalières.

Le manifeste `raw/firms/coverage.json` décrit la période **demandée**, le fichier, son SHA-256, la zone, le produit et les lacunes connues. On ne déduit jamais la disponibilité des dates minimale et maximale des points. Seules les journées locales entièrement contenues dans les intervalles UTC sont utilisables. Une archive complète signifie que la période a été exportée, pas qu'un satellite a pu observer chaque maille chaque jour : nuages et interruptions instrumentales restent des limites. Ajouter les interruptions connues avec `--gaps` ; ne pas déclarer un CSV partiel comme un export complet.

### Reprise manuelle, notamment 2026

1. Ouvrir [NASA FIRMS Archive Download](https://firms.modaps.eosdis.nasa.gov/download/), se connecter soi-même par Earthdata ou code reçu par courriel.
2. Choisir **VIIRS NOAA-20, Standard Processing**, format **CSV**, toutes les confiances ; le script filtrera `n/h`. Ne pas mélanger NRT et SP pour compléter une saison.
3. Demander séparément les deux rectangles ci-dessus, du **31 mai 2026 au 31 octobre 2026 UTC inclus**. Le jour supplémentaire de mai couvre le début de la journée locale du 1er juin. Si SP ne couvre pas toute la période, importer seulement les intervalles réellement disponibles, avec leurs dates exactes. Répéter par année pour remplacer les résumés publics si nécessaire.
4. Enregistrer les exports dans `../../data/risque_ia/raw/firms/manual/` sous `jendouba_2026.csv` et `bargou_2026.csv`. Colonnes nécessaires : `latitude,longitude,acq_date,acq_time,satellite,instrument,confidence,version`. `acq_time` est HHMM UTC ; `type` est recommandé. Un fichier sans point doit conserver son en-tête complet.
5. Importer, préparer, reconstruire les cibles puis tester le modèle déjà entraîné :

```powershell
& $py -m risque_ia import-firms --csv ../../data/risque_ia/raw/firms/manual/jendouba_2026.csv --zone jendouba_nord --utc-start 2026-05-31 --utc-end 2026-10-31
& $py -m risque_ia import-firms --csv ../../data/risque_ia/raw/firms/manual/bargou_2026.csv --zone jebel_bargou --utc-start 2026-05-31 --utc-end 2026-10-31
& $py -m risque_ia prepare-firms
& $py -m risque_ia dataset
& $py -m risque_ia test
```

Pour des lacunes connues, créer par exemple `raw/firms/manual/gaps.json` contenant une liste JSON de dates locales `['AAAA-MM-JJ']` (utiliser des guillemets doubles JSON), et ajouter `--gaps <chemin>` à l'import. Une lacune reste exclue même si un autre extrait chevauche la période. Les options UTC doivent correspondre aux dates réellement demandées, pas à un exemple recopié si le téléchargement était plus court. L'[API NASA Area](https://firms.modaps.eosdis.nasa.gov/api/area/) exige une MAP_KEY ; elle n'est pas utilisée par défaut. Ne jamais coller une clé dans un notebook, le dépôt ou le chat.

### Météo

[Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api), modèle **ERA5** constant, agrégats quotidiens Africa/Tunis : température maximale °C, humidité relative moyenne %, vent maximal à 10 m km/h, précipitations mm. ERA5 est choisi car ERA5-Land seul n'offre pas directement le vent et la pluie requis. ERA5 a une résolution d'environ 25 km : plusieurs mailles de 1 km partagent la même information, et le prototype utilise un seul point par zone (coordonnées configurables). La finesse géométrique de la carte n'est donc pas une précision météo de 1 km.

Les requêtes sont groupées par point et année ; leur JSON est mis en cache selon tous les paramètres. Le fichier de provenance contient aussi le point réellement retourné par l'API et le nombre de journées incomplètes. Le téléchargement démarre 67 jours avant le début demandé. Les données manquantes restent manquantes : aucune pluie absente n'est remplacée par zéro. Une journée cible est exclue si une variable nécessaire manque. Une réanalyse est publiée avec retard et peut être révisée : cette démonstration reproduit une séparation temporelle des variables, **pas une prévision opérationnelle disponible en temps réel**.

## Apprentissage et évaluation

### Test 2026 sur la demande NASA 863254 (modèle déjà entraîné)

Les deux exports nationaux reçus sont traités séparément par `evaluate-exports`. Cette commande réutilise le modèle, les variables, les mailles et les seuils existants ; elle ne lance jamais `train`. Le NRT est autorisé **uniquement** dans ce chemin de test provisoire ; les imports et l'apprentissage historiques restent réservés au standard.

Depuis la racine, avec l'environnement existant :

```powershell
Set-Location C:\Users\karou\GhabaWatch
$py = (Resolve-Path .\.venv-ia\Scripts\python.exe).Path
Set-Location .\modules\risque_ia
& $py -m risque_ia evaluate-exports --archive ../../data/risque_ia/raw/firms/manual/fire_archive_J1V-C2_863254.csv --nrt ../../data/risque_ia/raw/firms/manual/fire_nrt_J1V-C2_863254.csv
& $py -m pytest -q --basetemp outputs/pytest-evaluation
```

La confirmation NASA fournie par Hadil indique Tunisie, 1er juin–31 octobre 2026, source `jpss1-viirs-c2`, sans fuseau ni bornes spécifiques SP/NRT. Le standard contient des points nationaux chaque date UTC du 1er juin au 31 août ; le NRT, chaque date du 1er septembre au 31 octobre. **Ces dates de détection ne sont pas un calendrier de disponibilité instrumentale.** L'évaluation suppose explicitement que chaque journée UTC représentée dans l'export national est exportée complètement. Aucun zéro n'est créé pour les journées nationales absentes. L'absence de point dans une zone un jour représenté dans le fichier national signifie « aucune détection retenue dans l'export », sans prouver l'absence de feu.

Pour exiger des journées locales complètes, le 1er juin Tunis reste inconnu faute d'information sur le 31 mai UTC. Le test standard est **partiel**, du **2 juin au 31 août** (91 jours, métriques conditionnelles à l'hypothèse d'export complet). Le cumul **provisoire SP+NRT** va du **2 juin au 31 octobre** (152 jours), avec le 1er septembre traversant la frontière SP/NRT. Le NRT seul ne suffit pas à couvrir la première heure locale du 1er septembre. La complétude intrajournalière et les interruptions satellitaires ne sont pas certifiées par les CSV. Le champ `type`, absent du NRT, ne permet pas le même filtrage végétation que pour le standard ; cela limite aussi la comparaison entre périodes.

Les points sont dédupliqués par position/date-heure/satellite avec priorité au SP, y compris lorsqu'un point SP est ensuite rejeté par les filtres. Plusieurs points dans la même maille le même jour ne créent qu'une cible positive. Le rapport conserve les inconnues comme valeurs nulles et distingue trois périmètres : standard partiel, cumul provisoire, et extension septembre–octobre seulement.

Sorties : `outputs/test_final.json` (**standard partiel conditionnel**), `outputs/test_provisoire_2026.json`, et `outputs/evaluation_863254/` avec inspection des CSV, couverture journalière, scores/cibles avec inconnues, résultats détaillés, tableau des mailles observées le 28 août et GeoJSON d'observations séparé. Les tables historiques et les fichiers de carte existants restent inchangés ; les anciens manifests « sans données 2026 » restent donc des preuves de l'état historique, pas la source de cette nouvelle commande. Les résultats versionnables sont dans [docs/resultats_test_863254.json](docs/resultats_test_863254.json) et leur interprétation dans le [bilan](docs/BILAN.md#résultats-après-réception-de-la-demande-nasa-863254).

### Commandes historiques de préparation et entraînement

```powershell
& $py -m risque_ia train
& $py -m risque_ia test
& $py -m pytest -q --basetemp outputs/pytest-temp
& $py scripts/execute_notebook.py
```

Une ligne est une maille retenue et une cible J+1. `target=1` signifie au moins une détection retenue ce jour-là dans cette maille ; `target=0` signifie aucune détection enregistrée **sur une période d'archive disponible**. Les jours non couverts sont exclus et listés dans `outputs/missing_firms_days.json`.

Les prédicteurs sont le couvert arboré fixe, la température maximale de J, l'humidité moyenne de J, le vent maximal de J, la pluie cumulée de J−6 à J et la durée sèche finissant à J. Un jour sec a moins de 1 mm de pluie, seuil configurable. La durée sèche est plafonnée à 60 jours et requiert 60 jours de pluie non manquante ; c'est une variable censurée explicitement, pas la durée exacte au-delà de 60 jours. Ni la météo ni les observations FIRMS de J+1 n'entrent dans les variables.

Par défaut : entraînement **2022–2024**, validation **2025**, test réservé **2026**, mois **juin–octobre**. Les comptes maille-jours/positifs par année et zone sont affichés avant le calcul et enregistrés dans `counts_year_zone.csv`. Des saisons manquantes ne sont pas complétées par des zéros. Le modèle peut être entraîné sans les observations test 2026 ; la commande `test` les exige. Lorsqu'elles arrivent, reconstruire `dataset` et tester sans réentraîner : une empreinte vérifie que train et validation n'ont pas changé.

RandomForestClassifier reproductible (graine 42), 150 arbres, profondeur maximale 14, CPU ; deux tailles minimales de feuilles (5 et 25), poids `balanced_subsample` uniquement à l'entraînement. Les candidats sont comparés sur l'Average Precision de validation, puis F1 en cas d'égalité. Le seuil binaire maximise F1 sur la validation uniquement. Aucune sous-sélection des négatifs n'est appliquée en validation ou test. Une référence constante estime la fréquence des détections par maille-jour sur l'entraînement et choisit aussi son seuil sur validation. Le modèle final reste entraîné sur 2022–2024 pour préserver la validation et le test.

`validation.json` et `test_final.json` rapportent précision, rappel, F1, matrice de confusion `[TN, FP; FN, TP]`, Average Precision, score de Brier et tableau de fiabilité (score moyen/fréquence observée par tranche). `null` indique une métrique indéfinie, avec sa limite explicitée. Moins de 20 maille-jours positifs déclenche le signal d'événements rares ; ce seuil n'assure pas à lui seul une évaluation robuste. Sans deux classes dans l'entraînement ou la validation, le module s'arrête avec une explication au lieu de mélanger les années.

Un point chaud est un indice d'activité thermique ; son absence ne prouve pas l'absence de feu. Plusieurs jours positifs et plusieurs mailles voisines peuvent correspondre au même incendie : les observations ne sont pas indépendantes. L'évaluation temporelle dans les mêmes zones ne mesure pas la généralisation à une nouvelle région. Les poids de classes peuvent déséquilibrer l'interprétation probabiliste : **la sortie reste un score de risque**, jamais un pourcentage de chance d'incendie. Le tableau de fiabilité est descriptif, surtout avec peu d'incendies indépendants ; aucune calibration n'est déclarée acquise.

## Exporter une autre date sans réentraîner

```powershell
& $py -m risque_ia export --date 2026-08-28
& $py -m risque_ia export --date 2026-08-29
& $py scripts/verify_exports.py
```

Le modèle et la légende restent identiques. L'export exige les variables de la veille pour **toutes** les mailles et refuse un export incomplet. Il remplace localement `outputs/GW_IA_RisqueFeu.geojson` et `outputs/GW_IA_RisqueFeu.png`. Le GeoJSON polygonal WGS84 comporte exactement `cell_id, zone, date_cible, pct_arbore, score_rf, indice_risque, classe_risque`. L'indice est `100 × score_rf`, arrondi à deux décimales, et ne représente pas une probabilité calibrée.

Les cinq classes du prototype sont fixées par les quantiles 20/40/60/80 % des scores **strictement positifs de validation 2025** et stockées avec le modèle. Les nombreux scores nuls restent ainsi dans la classe faible. Si ces quantiles se répètent, le repli utilise quatre coupures équidistantes entre zéro et le maximum de validation ; si tous les scores sont nuls, le classement est refusé. Intervalles fermés à gauche et ouverts à droite (dernière classe incluant 1), couleurs : faible `#2c7bb6`, modéré `#abd9e9`, élevé `#ffffbf`, très élevé `#fdae61`, extrême `#d7191c`. Les seuils numériques et la méthode effectivement retenus sont dans `outputs/risk_legend.json`. Certaines classes peuvent être vides pour une date donnée ; les seuils ne sont jamais recalculés date par date.

Les observations sont lues **après** les prédictions et enregistrées séparément dans `GW_IA_Observations.geojson`. Consulter aussi `observations_status.json` : un fichier vide avec une zone non couverte ne veut pas dire « aucun feu ». Les exports locaux ne changent aucun service en ligne.

## Démonstration de Hadil (5–7 minutes)

1. Montrer les deux emprises et l'aperçu `GW_IA_CouvertArbore.png` : expliquer 1 km UTM, bords découpés, classe 10, seuil et effectifs.
2. Montrer `sources.json` et `counts_year_zone.csv` : propres téléchargements, satellite unique, lacunes et périodes réellement disponibles.
3. Dans le notebook, illustrer `date_information = date_cible − 1 jour`, pluie passée et absence d'information cible dans les variables.
4. Ouvrir `validation.json`, comparer RF/référence, montrer les faux positifs/faux négatifs et les limites du tableau de fiabilité. Si le test 2026 est absent, le dire avant de montrer la carte.
5. Exécuter `export --date 2026-08-28`, ouvrir le PNG et afficher les dix mailles aux scores les plus élevés. Refaire pour le 29 août sans entraîner ; les couleurs ont les mêmes seuils. Restaurer le 28 août pour l'import convenu.
6. Ouvrir les observations seulement après la carte. Si elles manquent, présenter la méthode de comparaison, pas une validation fictive. Terminer par les limites : thermique ≠ feu confirmé, couvert fixe, météo partagée, événements dépendants et score non calibré.

## ArcGIS Online : opérations manuelles pendant la séance

Le fichier à publier après un export réussi est **`modules/risque_ia/outputs/GW_IA_RisqueFeu.geojson`** depuis la racine. Il ne faut pas publier une sortie du dossier `pytest-temp`, qui contient des données synthétiques.

1. Se connecter à son organisation ArcGIS Online avec un compte autorisé à publier. Dans **Contenu → Nouvel élément → Votre appareil**, choisir le GeoJSON et demander l'ajout avec création d'une **couche d'entités hébergée**. Garder le titre `GW_IA_RisqueFeu`, renseigner les tags GhabaWatch, IA, prototype, et la description « simulation historique, score non calibré ».
2. Ouvrir la couche dans **Map Viewer**. Dans **Styles**, choisir `classe_risque`, style **Types / symboles uniques** ; appliquer les cinq couleurs ci-dessus dans l'ordre faible → extrême, avec des contours fins. Enregistrer la carte. Les valeurs de seuil de `risk_legend.json` restent celles du modèle.
3. Dans **Fenêtres contextuelles**, donner le titre `Risque estimé — {zone}` et afficher `zone`, `date_cible`, `indice_risque`, `classe_risque` ; renommer lisiblement les libellés. Ajouter « Indice du prototype, pas une probabilité d'incendie ». La date reste une chaîne ISO pour garder le schéma identique entre mises à jour.
4. Depuis la page de l'élément, **Partager → Modifier le partage des groupes**, choisir le groupe **GhabaWatch**, enregistrer. Ne pas rendre public sans décision de l'équipe. Si le groupe n'apparaît pas, vérifier son adhésion avec le responsable.
5. Pendant la séance, ouvrir la carte commune avec le membre qui peut la modifier. **Ajouter → Parcourir les couches → Mes groupes → GhabaWatch**, choisir `GW_IA_RisqueFeu`, ajouter, vérifier l'ordre et la légende puis enregistrer la carte commune. Cette étape est réalisée manuellement par l'équipe.
6. Pour une nouvelle date, régénérer **le même nom de fichier et exactement les mêmes champs/types**. Page de la couche hébergée → **Mettre à jour les données → Écraser toute la couche** ; sélectionner le nouveau `GW_IA_RisqueFeu.geojson`. Cette opération remplace les données et conserve l'URL et les références dans les cartes ; contrôler ensuite la légende et la fenêtre contextuelle. **Ne jamais supprimer la couche.** Si Écraser n'est pas disponible, vérifier qu'on est propriétaire, sur la couche source et non une vue, et les restrictions de synchronisation avant d'agir.

Références officielles : [publication depuis GeoJSON](https://doc.esri.com/en/arcgis-online/latest/manage-data/publish-features.html), [écrasement d'une couche hébergée](https://doc.esri.com/en/arcgis-online/latest/manage-data/overwrite-hosted-feature-layer.html). Aucune de ces opérations n'est exécutée par les scripts.

## Organisation et vérifications

`risque_ia/grid.py` construit la grille ; `sources.py` acquiert les sources et vérifie la couverture ; `dataset.py` construit les variables et cibles ; `model.py` sélectionne le RF sur validation et teste séparément ; `export.py` valide le GeoJSON et dessine les aperçus ; `__main__.py` fournit les commandes. Les tests contrôlent dimensions, couverture géométrique, identifiants stables, dates locales, doublons, filtres de capteur, lacunes non négativées, décalage J/J+1, partitions chronologiques, métriques indéfinies, bornes et schéma du GeoJSON, ainsi qu'une chaîne complète sur données **explicitement synthétiques**. Les tests techniques ne constituent pas des résultats scientifiques.
