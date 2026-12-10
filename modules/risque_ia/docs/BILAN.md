# Bilan du premier avancement — Hadil Karous

Travail effectué sur la branche **hadil**, le **3 décembre 2026**. Aucun commit, push ni changement dans ArcGIS Online. Le module est indépendant des fichiers des autres membres.

**Mise à jour après réception NASA 863254 : le test standard 2026 est maintenant exécuté, mais PARTIEL et conditionnel à la complétude des journées d'export représentées ; un résultat SP+NRT provisoire est fourni séparément.** Les mentions de blocage ci-dessous décrivent l'état avant réception. Les résultats actuels figurent dans la section « Résultats après réception de la demande NASA 863254 ».

## Livrables

Dans `modules/risque_ia/` : scripts Python de grille, acquisition, préparation, RF, évaluation et export ; `config.json` ; dépendances et verrou des versions testées ; neuf tests ; notebook `notebooks/01_demonstration.ipynb` ; README français avec commandes PowerShell, reprise FIRMS manuelle et guide ArcGIS Online. `.gitignore` exclut l'environnement, les données, les caches, les modèles et les sorties locales.

## Exécutions réelles

| Étape | Résultat vérifié |
|---|---|
| Installation | CPython 3.13.1, environnement `.venv-ia`, `pip check` réussi |
| Grille UTM 32N | Jendouba : 2 334 mailles, dont 190 de bord ; Bargou : 812, dont 110 de bord |
| WorldCover 2021 v200 | Propres extraits COG ; seuil arboré 20 % ; 1 236 mailles retenues à Jendouba et 289 à Bargou ; 3 petites mailles de Jendouba sans couverture raster exploitable exclues |
| Open-Meteo ERA5 | 3 664 journées-points, du 26 octobre 2021 au 31 octobre 2026, zéro ligne incomplète sur les quatre variables ; cache local |
| NASA FIRMS | Propres archives annuelles NOAA-20 SP Tunisie 2022–2025 ; 512 détections filtrées et affectées aux deux zones avant sélection forestière ; 2 914 journées-zones d'archive utilisables |
| Apprentissage | 699 975 maille-jours, 136 positifs, juin–octobre 2022–2024 |
| Validation | 233 325 maille-jours, 21 positifs, juin–octobre 2025 |
| Export historique | 1 525 polygones WGS84 pour le 28 août 2026, variables limitées au 27 août |
| Autre date | 29 août 2026 exporté sans réentraînement ; légende identique et SHA-256 du modèle inchangé ; export du 28 août restauré |
| Vérifications | **9 tests réussis**, dimensions/identifiants, décalage J/J+1, années, lacunes, bornes et validité GeoJSON ; notebook exécuté entièrement ; deux PNG inspectés visuellement |

Les tests synthétiques restent exclusivement dans `outputs/pytest-temp/`. Les métriques suivantes viennent des données **réelles**.

## Validation 2025 : résultat faible

| Métrique | Random Forest | Référence de fréquence |
|---|---:|---:|
| Précision | 0,00250313 | 0,00009000 |
| Rappel | 0,09523810 | 1,00000000 |
| F1 | 0,00487805 | 0,00017999 |
| Average Precision | 0,00033326 | 0,00009000 |
| Brier (plus petit = meilleur) | 0,00048897 | 0,00009001 |

RF retenu : 150 arbres, profondeur maximale 14, feuilles minimales 5, graine 42. Seuil binaire sélectionné sur la validation : **0,1273542934**. Matrice `[TN, FP ; FN, TP]` : **`[[232507, 797], [19, 2]]`**. Seulement deux des 21 positifs sont retrouvés ; la meilleure AP que la référence ne suffit pas à rendre le modèle performant. Le RF a ici un Brier moins bon que la référence.

La fiabilité observée ne permet pas d'interpréter les scores comme des probabilités : dans la tranche de scores `[0 ; 0,1[`, le score moyen est environ 0,00666, contre une fréquence observée d'environ 0,0000821. Les 21 maille-jours positifs peuvent en outre appartenir à un petit nombre d'incendies. **Ce livrable est une démonstration technique de classement à améliorer.**

Les coupures de classes issues des scores strictement positifs de validation sont **0,00611844 ; 0,01129099 ; 0,01939718 ; 0,03664963**. Elles restent fixes entre dates. Les classes « faible » à « extrême » sont relatives au prototype ; « extrême » ne signifie pas une forte probabilité absolue d'incendie.

## Historique — vérification avant réception des CSV, le 10 décembre 2026

La branche `hadil` était propre au début de cette vérification. Le bilan, le README, `config.json`, le manifeste FIRMS, les CSV bruts du dépôt/cache, les tables préparées et le modèle existant ont été inspectés. Aucun CSV réel d'observations 2026 n'est présent dans `data/risque_ia/` ; les jeux synthétiques de tests n'ont pas été utilisés. Les tables `firms_coverage.csv`, `firms_detections.csv` et `dataset.csv.gz` ne contiennent aucune journée test 2026.

### Période exacte et modèle conservé

- Satellite : **VIIRS NOAA-20 / JPSS-1**, code `N20`, produit **`VIIRS_NOAA20_SP`** (Standard Processing), confiance nominale/haute `n/h`, type végétation 0 lorsqu'il existe.
- Cibles de test : **du 1er juin au 31 octobre 2026 inclus**, soit **153 journées Africa/Tunis** par zone. Le test porte sur toute la saison, pas seulement le 28 août.
- Intervalle UTC nécessaire : **du 31 mai 2026 à 23:00 UTC inclus au 31 octobre 2026 à 23:00 UTC exclu**. Pour un formulaire à dates entières UTC, demander **du 31 mai au 31 octobre 2026 inclus**.
- Les 233 325 lignes de variables prédictives attendues sont disponibles. Ce sont les observations cibles FIRMS qui manquent.
- Modèle, configuration, validation et carte locale du 28 août conservés. Aucun réentraînement ni ajustement sur 2026. L'empreinte train/validation correspond toujours à celle enregistrée dans le modèle.
- Seuil binaire inchangé : **0,12735429340143634** ; fréquence et seuil de la référence : **0,00019429265330904674**. Les quatre coupures cartographiques restent celles indiquées plus haut.
- SHA-256 du modèle : `497db869c1d9d8408a6fbdd29474e047554e5d0c651055cafe1012913556a2dc`.

### Couverture réellement disponible et métriques

| Zone | Mailles | Jours attendus | Jours FIRMS couverts | Mailles-jours évaluables | Mailles-jours inconnues |
|---|---:|---:|---:|---:|---:|
| Jendouba nord | 1 236 | 153 | 0 | 0 | 189 108 |
| Jebel Bargou | 289 | 153 | 0 | 0 | 44 217 |
| Total | 1 525 | 306 journées-zones | 0 | **0** | **233 325** |

**Cas positifs 2026 : inconnus, pas zéro. Précision, rappel, F1, Average Precision et AP de la référence sur 2026 : non calculables en l'état.** Aucune comparaison RF/référence sur 2026 n'est annoncée. Les métriques de validation 2025, conservées plus haut, ne sont pas des métriques de test 2026.

La commande `python -m risque_ia test` a été relancée et a refusé le calcul avec : « Aucun jour test couvert par FIRMS. Importer l'archive 2026, puis reconstruire dataset. Aucun résultat de test calculé. » Aucune période manquante n'a été convertie en journées négatives. Le fichier d'observations du 28 août reste vide avec `covered_zones: []` ; cela ne prouve aucune absence de feu.

### Tentatives officielles et blocage précis

Le **10 décembre 2026**, les requêtes suivantes ont été réalisées :

1. [Catalogue annuel public NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/data/country/yearly_summary_files.txt) : **HTTP 200**, archives NOAA-20 Tunisie présentes pour 2022–2025, aucune entrée pour 2026.
2. URL annuelle construite selon le schéma officiel des années précédentes, `https://firms.modaps.eosdis.nasa.gov/data/country/viirs-jpss1/2026/viirs-jpss1_2026_Tunisia.csv` : **HTTP 404**, aucun CSV récupéré.
3. [Archive Download](https://firms.modaps.eosdis.nasa.gov/download/) : **HTTP 200**, mais l'export sur demande nécessite une connexion **Earthdata ou par code reçu par courriel**. Aucune demande d'export authentifiée n'a été soumise.
4. L'[API Area](https://firms.modaps.eosdis.nasa.gov/api/area/) et son [contrôle de disponibilité](https://firms.modaps.eosdis.nasa.gov/api/data_availability/) nécessitent une **MAP_KEY**. Aucune clé n'est disponible dans les variables d'environnement prévues ; l'API authentifiée n'a pas été appelée. Aucune clé n'a été demandée dans le chat.

La page NASA précise que les données NRT sont remplacées par les données scientifiques standard avec **environ cinq mois de retard**. Il n'est donc pas établi que la totalité de juin–octobre 2026 soit déjà disponible en SP. **Ne pas remplacer SP par NRT pour débloquer artificiellement le test et ne pas filtrer quelques lignes NRT tout en déclarant le reste de leur période comme couvert.** L'absence du résumé annuel public ne prouve pas à elle seule l'absence de tous les extraits SP sur demande ; leur disponibilité exacte doit être vérifiée après connexion.

### Téléchargement manuel et commande de reprise

1. Ouvrir **https://firms.modaps.eosdis.nasa.gov/download/** et se connecter soi-même (Earthdata ou courriel). Choisir **VIIRS NOAA-20, résolution 375 m**, **Standard Processing** si le choix est proposé, format **CSV**, toutes les confiances (`n/h` seront filtrées à l'import). Si le site fournit un export automatique SP/NRT, contrôler `version` : le module refuse les lignes NRT/RT.
2. Demander deux extraits rectangulaires, dates UTC **2026-05-31 → 2026-10-31 incluses** :

   | Fichier à enregistrer | Ouest | Sud | Est | Nord |
   |---|---:|---:|---:|---:|
   | `jendouba_2026.csv` | 8,55 | 36,55 | 9,05 | 37,00 |
   | `bargou_2026.csv` | 9,45 | 35,95 | 9,75 | 36,20 |

3. Placer les CSV dans le dossier Windows déjà créé : **`C:\Users\karou\GhabaWatch\data\risque_ia\raw\firms\manual\`**. Conserver aussi la confirmation NASA des dates/emprises réellement exportées et toute information de lacune. Un export complet pour toute la Tunisie est également utilisable pour les deux imports ; le script découpe les rectangles, sans modifier les seuils.
4. Schéma attendu : **`latitude,longitude,acq_date,acq_time,satellite,instrument,confidence,version`**, colonne `type` recommandée ; `acq_date` en `YYYY-MM-DD`, `acq_time` en **HHMM UTC**, `satellite=N20`, `instrument=VIIRS`. Un CSV sans détection doit conserver ses en-têtes et sa preuve de couverture.
5. **Seulement si les deux exports couvrent réellement toute la période demandée en SP**, exécuter dans PowerShell :

```powershell
Set-Location C:\Users\karou\GhabaWatch
$py = (Resolve-Path .\.venv-ia\Scripts\python.exe).Path
Set-Location .\modules\risque_ia
& $py -m risque_ia import-firms --csv ../../data/risque_ia/raw/firms/manual/jendouba_2026.csv --zone jendouba_nord --utc-start 2026-05-31 --utc-end 2026-10-31
if ($LASTEXITCODE -ne 0) { throw 'Import Jendouba refuse ; verifier le CSV et sa couverture.' }
& $py -m risque_ia import-firms --csv ../../data/risque_ia/raw/firms/manual/bargou_2026.csv --zone jebel_bargou --utc-start 2026-05-31 --utc-end 2026-10-31
if ($LASTEXITCODE -ne 0) { throw 'Import Bargou refuse ; verifier le CSV et sa couverture.' }
& $py -m risque_ia prepare-firms
if ($LASTEXITCODE -ne 0) { throw 'Preparation FIRMS echouee.' }
& $py -m risque_ia dataset
if ($LASTEXITCODE -ne 0) { throw 'Construction du jeu echouee.' }
& $py -m risque_ia test
if ($LASTEXITCODE -ne 0) { throw 'Evaluation non realisee ; lire le message precedent.' }
Get-Content -Encoding utf8 .\outputs\test_final.json
```

Si SP ne couvre qu'une partie de la saison, **ne pas exécuter ces imports en attestant les dates complètes** : indiquer les bornes réelles à `--utc-start`/`--utc-end`, importer séparément les intervalles disponibles et déclarer les lacunes locales via `--gaps` (voir README). Les dates non couvertes restent inconnues. La commande `test` n'évalue que les lignes disponibles ; un résultat portant sur moins de **233 325** maille-jours doit être présenté comme un **test partiel**, en détaillant les dates manquantes. Les seuils et le modèle doivent rester inchangés.

Le rapport attendu après une reprise réussie est `C:\Users\karou\GhabaWatch\modules\risque_ia\outputs\test_final.json`. Ne pas lancer `train`, changer de satellite ou ajuster le seuil pour terminer ce test. La carte existante n'a pas besoin d'être republiée pour effectuer l'évaluation.

### Conclusion de cette vérification

Le pipeline dispose des prédicteurs et du modèle, mais **l'évaluation finale 2026 reste bloquée par l'accès aux observations FIRMS SP**. Les résultats actuels ne permettent pas de conclure à une performance en 2026. La validation 2025 reste faible (2 positifs retrouvés sur 21, 797 faux positifs) et les scores ne sont pas des probabilités d'incendie calibrées. Commit, push et partage ArcGIS restent à la charge de Hadil.

Preuves locales de cette vérification : `outputs/evaluation_2026_audit.json` (couverture attendue/disponible, dates manquantes, métriques nulles et paramètres figés), `outputs/evaluation_2026_before.json` (empreintes initiales), `data/risque_ia/raw/firms/check_2026_12_10/download_check.json` à la racine (statuts HTTP, catalogue et page de connexion sauvegardés). Ces fichiers restent hors Git conformément aux règles du module.

## Résultats après réception de la demande NASA 863254

### Inspection des deux CSV nationaux

Fichiers lus dans `C:\Users\karou\GhabaWatch\data\risque_ia\raw\firms\manual\`. D'après la confirmation NASA transmise par Hadil, la demande concerne **la Tunisie, du 1er juin au 31 octobre 2026, source `jpss1-viirs-c2`**. Le courriel ne précise ni fuseau ni bornes propres au standard/NRT.

| Fichier | Lignes | Satellite/instrument | Version | Première détection UTC | Dernière détection UTC |
|---|---:|---|---|---|---|
| `fire_archive_J1V-C2_863254.csv` | 2 209 | N20 / VIIRS | `2` (Standard Processing) | 01/06/2026 00:41 | 31/08/2026 11:59 |
| `fire_nrt_J1V-C2_863254.csv` | 1 034 | N20 / VIIRS | `2.0NRT` | 01/09/2026 00:20 | 31/10/2026 01:37 |

Colonnes utiles communes : `latitude, longitude, acq_date, acq_time, satellite, instrument, confidence, version`. Les fichiers comportent aussi `brightness, scan, track, bright_t31, frp, daynight` ; aucune de ces informations du jour cible n'est utilisée comme prédicteur. Le standard possède en plus `type`, absent du NRT.

Coordonnées finies et en degrés WGS84 valides. Standard : longitudes **7,83207 à 11,19592**, latitudes **30,90434 à 37,34278** ; NRT : longitudes **8,16139 à 11,10817**, latitudes **31,00263 à 37,31898**. Tous les points portent le satellite et l'instrument attendus. Confiances standard : `n=1583, h=211, l=415` ; NRT : `n=896, h=29, l=109`. Le protocole conserve `n/h` et exclut `l`. Le filtre `type=0` est appliqué au standard ; pour le NRT, le type végétation reste invérifiable. Le standard contient 1 774 points de type 0, 428 de type 2 et 7 de type 3 avant filtre de confiance.

| Source | Jendouba : points bruts → retenus | Bargou : points bruts → retenus | Points nationaux retenus |
|---|---:|---:|---:|
| Standard | 68 → 60 | 41 → 35 | 1 377 |
| NRT | 20 → 15 | 86 → 86 | 925 |

Les premières/dernières dates **de détection dans les zones** sont le 20 juin/29 août à Jendouba et le 13 juillet/31 août à Bargou pour le standard ; le 9 septembre/27 octobre à Jendouba et le 1er septembre/18 octobre à Bargou pour le NRT. **Ces dates locales de présence de points ne définissent pas la couverture** : les deux fichiers portent sur tout le pays.

Aucun doublon exact position/date-heure/satellite n'a été trouvé, ni dans les fichiers ni entre eux. Après filtres, 196 points sont affectés aux deux grilles. La cible compte une seule fois chaque maille-jour, même s'il y a plusieurs passages ou points. Le code donne priorité au standard si un futur export comporte un chevauchement SP/NRT, même si le point standard est ensuite rejeté par les filtres.

### Couverture et caractère partiel

Toutes les dates UTC du **1er juin au 31 août** apparaissent dans le fichier national standard **avant filtrage** ; toutes celles du **1er septembre au 31 octobre** apparaissent dans le NRT. Un jour sans point dans Jendouba ou Bargou n'est donc pas supprimé parce que la zone n'a pas de détection ce jour-là.

Cependant, les lignes d'un CSV de points ne prouvent ni la complétude intrajournalière de l'export, ni le fonctionnement du satellite, ni l'observation sous les nuages. Les bornes propres aux deux traitements ne sont pas précisées dans le courriel. **Les métriques ci-dessous sont conditionnelles à l'hypothèse que chaque journée UTC représentée dans l'export national est exportée complètement.** Elles ne constituent pas une certification de la couverture instrumentale.

Le 1er juin à Tunis commence le **31 mai à 23:00 UTC** ; cette heure n'est pas vérifiable dans les fichiers. Par prudence, toute cette première journée locale reste inconnue. Une journée locale n'est évaluée que si toutes les dates UTC qu'elle traverse sont représentées dans le ou les fichiers correspondants.

| Périmètre | Journées locales effectivement évaluées | Jours | Mailles-jours | Mailles-jours inconnues sur la saison |
|---|---|---:|---:|---:|
| **Test principal STANDARD PARTIEL** | 02/06 → 31/08/2026 | 91 | **138 775** | **94 550** |
| **Cumul SP+NRT PROVISOIRE PARTIEL** | 02/06 → 31/10/2026 | 152 | **231 800** | **1 525** |
| Extension provisoire seulement | 01/09 → 31/10/2026 | 61 | **93 025** | Hors périmètre de cette ligne |

Le **1er septembre local** nécessite la fin du 31 août UTC (standard) et le début du 1er septembre UTC (NRT) : il figure uniquement dans le résultat combiné provisoire. Le NRT seul permettrait des journées complètes à partir du 2 septembre. Le 1er juin reste inconnu dans tous les résultats. Le test standard **n'est pas complet pour juin–octobre 2026** ; septembre et octobre ne deviennent pas des données standard parce qu'un export NRT existe.

### Résultats au seuil fixé sur 2025

Seuil RF conservé : **0,12735429340143634**. Fréquence de référence et seuil de référence conservés : **0,00019429265330904674**. Aucun arbre, paramètre, poids, seuil binaire ni coupure cartographique n'a été ajusté sur le test.

| Périmètre RF | Mailles-jours positives | Retrouvées (TP) | Manquées (FN) | Fausses alertes (FP) | Négatives correctement classées (TN) |
|---|---:|---:|---:|---:|---:|
| Standard partiel | **47** | **4** | **43** | **5 954** | 132 774 |
| Cumul provisoire SP+NRT | **70** | **4** | **66** | **5 960** | 225 770 |
| Extension septembre–octobre | **23** | **0** | **23** | **6** | 92 996 |

Ces nombres concernent des **mailles-jours**, pas un nombre d'incendies indépendants. Une « fausse alerte » signifie ici une prédiction positive sans détection FIRMS retenue dans l'export, pas la preuve d'une absence de feu sur le terrain.

| Métrique | RF standard partiel | Référence standard | RF cumul provisoire | Référence cumul provisoire |
|---|---:|---:|---:|---:|
| Précision | **0,00067137** (0,0671 %) | 0,00033868 | **0,00067069** (0,0671 %) | 0,00030198 |
| Rappel | **0,08510638** (8,51 %) | 1,00000000 | **0,05714286** (5,71 %) | 1,00000000 |
| F1 | **0,00133222** | 0,00067713 | **0,00132582** | 0,00060379 |
| Average Precision | **0,00055954** | **0,00033868** | **0,00044020** | **0,00030198** |
| Brier (plus petit = meilleur) | 0,00451580 | 0,00033858 | 0,00283734 | 0,00030190 |

Sur l'extension septembre–octobre seule : précision, rappel et F1 RF sont **nuls** ; l'AP RF est **0,00024725**, identique à la référence **0,00024725**. Sur le standard, l'AP RF est environ **1,65 fois** celle de la référence ; le cumul provisoire atteint environ **1,46 fois**. Cette amélioration de classement reste limitée : 4 positives seulement sont retrouvées, au prix de milliers de fausses alertes. Le Brier RF reste moins bon que celui de la référence.

La référence conserve le score constant appris sur 2022–2024. Avec son seuil choisi sur 2025, elle classe toutes les mailles-jours comme positives : elle retrouve 47/47 positives et produit 138 728 fausses alertes sur le standard ; 70/70 et 231 730 sur le cumul provisoire. Son rappel de 100 % est donc trivial et sa précision très faible. L'AP d'un score constant correspond à la fréquence des positives du périmètre testé, sans réestimer sa fréquence d'entraînement.

Par zone, le standard contient **29 positives à Jendouba**, dont 4 retrouvées et 25 manquées (3 201 fausses alertes), et **18 à Bargou**, toutes manquées (2 753 fausses alertes). Le cumul provisoire conserve 29 positives à Jendouba et en compte 41 à Bargou ; aucune positive de Bargou n'est retrouvée. Le NRT n'ayant pas de champ `type`, sa comparaison au standard est en outre moins spécifique au feu de végétation.

### Comparaison de la carte du 28 août 2026

Les observations de cette date proviennent **du standard uniquement**, après conversion UTC → Africa/Tunis et filtres du protocole. Les classes et scores de toutes les mailles ont été comparés à **`outputs/GW_IA_RisqueFeu.geojson`** : ils correspondent au modèle figé, sans modification du fichier de carte. Aucune opération sur ArcGIS Online n'a été réalisée.

| Zone | Points retenus | Mailles boisées avec détection | Faible | Modéré | Élevé | Très élevé | Extrême |
|---|---:|---:|---:|---:|---:|---:|---:|
| Jendouba nord | **19** | **9** | **1** | 0 | 0 | **6** | **2** |
| Jebel Bargou | **2** | **2** | **2** | 0 | 0 | 0 | 0 |

Aucune maille observée ce jour-là n'est hors de la sélection forestière. À Jendouba, 8 des 9 mailles observées étaient donc en classe « très élevé » ou « extrême », mais **les 11 mailles positives des deux zones restent toutes sous le seuil binaire 0,127354** : aucune n'est retrouvée au sens de la décision binaire. Les classes cartographiques sont des classes relatives du prototype, distinctes du seuil d'alerte et non des probabilités calibrées. Les deux mailles positives de Bargou portent un score nul et la classe « faible ».

Les identifiants, scores, classes et nombres de points par maille sont fournis dans `outputs/evaluation_863254/mailles_observees_28_aout.csv`. Les points sont exportés séparément dans `outputs/evaluation_863254/GW_IA_Observations_20260828.geojson` pour une éventuelle comparaison manuelle. La carte existante et sa publication n'ont pas été écrasées.

### Reproduction, contrôles et conclusion

```powershell
Set-Location C:\Users\karou\GhabaWatch
$py = (Resolve-Path .\.venv-ia\Scripts\python.exe).Path
Set-Location .\modules\risque_ia
& $py -m risque_ia evaluate-exports --archive ../../data/risque_ia/raw/firms/manual/fire_archive_J1V-C2_863254.csv --nrt ../../data/risque_ia/raw/firms/manual/fire_nrt_J1V-C2_863254.csv
& $py -m pytest -q --basetemp outputs/pytest-evaluation --junitxml outputs/evaluation_863254/tests.xml
```

**13 tests réussis** : les 9 tests du pipeline initial et 4 contrôles supplémentaires sur l'autorisation explicite du NRT, la frontière UTC/Tunis et les lacunes nationales, la priorité SP même en cas de rejet de confiance, les inconnues et l'unicité des cibles maille-jour. Les données synthétiques servent uniquement aux tests techniques, pas aux métriques ci-dessus.

Les SHA-256 du modèle, de la validation, de la grille, du jeu historique, de la météo et de la carte sont identiques avant/après. L'empreinte train/validation correspond au modèle ; le décalage J vers J+1 est contrôlé. Les résultats sont dans `outputs/test_final.json` (**standard partiel conditionnel**), `outputs/test_provisoire_2026.json`, `outputs/evaluation_863254/resultats.json` et [resultats_test_863254.json](resultats_test_863254.json). Le calendrier journalier et les cibles nulles explicites sont conservés dans les sorties de cette nouvelle commande ; les tables historiques ne sont pas réécrites pour y mélanger le NRT.

**Conclusion : le test standard est PARTIEL, et les métriques restent conditionnelles aux journées nationales représentées. Le modèle retrouve peu de positives et produit beaucoup de fausses alertes ; il n'est pas prêt pour un usage opérationnel.** Le complément NRT est provisoire et ne démontre pas une bonne performance sur septembre–octobre. Les scores restent des indices de prototype, sans interprétation en pourcentage de chance d'incendie. Commit, push et publication/partage ArcGIS restent à la charge de Hadil.

Référence de lecture des colonnes NASA : [description officielle VIIRS/FIRMS](https://firms.modaps.eosdis.nasa.gov/content/descriptions/FIRMS_VIIRS_Firehotspots.html) — `version` distingue le standard du NRT, et `type=0` correspond à un feu de végétation présumé.

## Fichier exact à importer

Depuis la racine du dépôt : **`modules/risque_ia/outputs/GW_IA_RisqueFeu.geojson`**. L'aperçu est `modules/risque_ia/outputs/GW_IA_RisqueFeu.png`. La date finale livrée est **2026-08-28**. Ces fichiers locaux existent et le GeoJSON a été validé. Lors de l'exécution initiale du 3 décembre, aucune publication n'avait été effectuée par l'agent. **Le 10 décembre, Hadil indique que sa carte du 28 août est déjà créée dans ArcGIS Online.** Aucune intervention sur cette carte ni sur son partage n'a été réalisée pendant la vérification du test.

Preuves locales : `outputs/validation.json`, `outputs/tests.xml`, `outputs/export_verification.json`, `outputs/01_demonstration.execute.ipynb`, `data/risque_ia/sources.json` à la racine et [verification_reelle.json](verification_reelle.json). Les avertissements de dépréciation Shapely et de transport du noyau local n'ont pas empêché les tests et le notebook de terminer.
