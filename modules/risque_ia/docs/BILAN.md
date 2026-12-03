# Bilan du premier avancement — Hadil Karous

Travail effectué sur la branche **hadil**, le **3 décembre 2026**. Aucun commit, push ni changement dans ArcGIS Online. Le module est indépendant des fichiers des autres membres.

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

## Blocage restant et reprise

L'archive annuelle FIRMS **2026 n'est pas proposée par le catalogue public consulté**. Le test final 2026 et la comparaison aux observations du 28 août n'ont donc pas été réalisés. La commande `test` a été exécutée et a refusé explicitement de calculer des métriques sans ces données. Le fichier d'observations est vide avec `covered_zones: []` : ce n'est pas une observation d'absence de feu.

Le [README](../README.md#reprise-manuelle-notamment-2026) fournit le lien NASA, les deux rectangles, NOAA-20 SP, les dates UTC, le format CSV, les dossiers et toutes les commandes de reprise. Après import, reconstruire `dataset` puis lancer `test` ; les données train/validation sont contrôlées par empreinte, sans réentraîner pour ajouter le test réservé.

## Fichier exact à importer

Depuis la racine du dépôt : **`modules/risque_ia/outputs/GW_IA_RisqueFeu.geojson`**. L'aperçu est `modules/risque_ia/outputs/GW_IA_RisqueFeu.png`. La date finale livrée est **2026-08-28**. Ces fichiers locaux existent et le GeoJSON a été validé ; **la couche n'a pas été publiée**.

Preuves locales : `outputs/validation.json`, `outputs/tests.xml`, `outputs/export_verification.json`, `outputs/01_demonstration.execute.ipynb`, `data/risque_ia/sources.json` à la racine et [verification_reelle.json](verification_reelle.json). Les avertissements de dépréciation Shapely et de transport du noyau local n'ont pas empêché les tests et le notebook de terminer.
