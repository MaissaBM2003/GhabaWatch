# Rapport de tests · Module 06

Validation du 3 décembre 2026, Windows, CPython 3.13.5 dans `.venv`. Versions principales observées : pytest 9.2.0, Rasterio 1.5.2, GeoPandas 1.2.1, Shapely 2.2.0, PyProj 3.8.0, pandas 3.1.2, NumPy 2.4.6 et ArcGIS API 2.4.4.

| Vérification exécutée | Résultat |
|---|---|
| `python -m pytest -q --tb=short --basetemp <dossier unique dans outputs/validation>` | 37 réussis, 0 échec, 3 tests réseau ignorés par défaut |
| `GW_RUN_LIVE_TESTS=1`, puis `python -m pytest -q tests -m live -p no:cacheprovider --tb=short` | 3 tests réseau réussis. Catalogue CDSE, Overpass et Living Atlas |
| `python -m pip check` | Aucune dépendance incohérente dans l’environnement de validation |
| `python -m compileall -q scripts tests` | Réussite |
| Notebook 01 via nbconvert | Exécuté avec les deux archives réelles. 4 362 lignes au total |
| Notebook 02 via nbconvert | Exécuté sur une grille synthétique de 64 pixels, dont 61 valides. Export EPSG:32632 et vecteurs EPSG:4326. L’exécution réelle signale l’absence de la scène avant |
| Notebook 03, historique | Exécuté avec les CSV réels et l’acquisition publique OSM. 25 paires |
| Notebook 03, direct simulé | Exécuté avec le flux public VIIRS du 3 décembre. Réponse fraîche et vide |
| Notebook 03 et CLI, synthétique | Une simulation à 1 500 m, un doublon à la relance CLI, zéro paire à 2 001 m |
| CLI, aperçus ArcGIS | 60 villages, 25 alertes rejouées avec option d’aperçu, 0 alerte directe ce jour-là, sévérité synthétique en prévisualisation |

Les sorties de notebooks sont conservées dans `outputs/validation/`. Les rapports de santé, exports et bases SQLite sont sous `outputs/alerts/` et `data/06-post-incendie-alerte/`. Les cas non vides du flux direct, les coupures réseau et la soumission SMTP sont testés avec doubles. Les tests de calcul incluent la calibration, les nuages, les seuils, la projection, les surfaces, la validité géométrique et un rejet de paire. Les éditions ArcGIS sont testées par mock et leur exécution authentifiée reste à valider.

La première tentative pytest a rencontré une interdiction de lecture du dossier temporaire utilisateur. La relance utilise un `--basetemp` sous les sorties locales. Le premier lancement nbconvert a rencontré une interdiction d’écriture dans le dossier Jupyter utilisateur. Le déplacement de `JUPYTER_CONFIG_DIR`, `JUPYTER_RUNTIME_DIR` et `IPYTHONDIR` dans les données locales a permis les exécutions. Une première collecte des tests réseau a exploré le dossier de validation. La configuration limite désormais la découverte à `tests/`.

Aucun téléchargement Sentinel-2 authentifié, envoi réel, partage ArcGIS ni planification réelle n’a été exécuté.
