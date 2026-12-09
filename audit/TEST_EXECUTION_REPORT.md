# Exécution des tests

Windows, Python 3.13.5, pytest 9.2.0, pluggy 1.7.0. Les tests M06 ont utilisé `.venv` avec GeoPandas 1.2.1, Rasterio 1.5.2, NumPy 2.4.6, pandas 3.1.2 et Matplotlib 3.11.2. Le test M04 a utilisé `.venv` avec les dépendances SciPy et scikit-learn déjà disponibles dans les site-packages de l’interpréteur de base. Le verrou M04 n’a pas été réinstallé. Aucun compte ArcGIS ni secret n’a été utilisé. Les suites, leurs fixtures et les scripts appelés ont été lus avant exécution. Les tests en réseau existaient dans M06 et sont restés désactivés, indépendamment des requêtes de métadonnées publiques.

| Cible | Exécution | Résultat |
|---|---|---|
| M06 `6b28871` depuis la racine | `python -m pytest modules/06-post-incendie-alerte/tests -m 'not network' -p no:cacheprovider -ra` | ImportError de `scripts.config` au chargement. Répertoire corrigé pour la suite. |
| M06 `6b28871` dans le module, backend par défaut | `python -m pytest tests -p no:cacheprovider -ra --basetemp <temp unique>` | 39 réussis, 2 échecs Tk/Tcl sur le rendu, 3 ignorés, 6,73 s. |
| M06 `6b28871` dans le module, `MPLBACKEND=Agg` | Même commande et variables sûres ci-dessous | 41 réussis, 0 échec, 3 opt-in réseau ignorés (CDSE, Overpass, Living Atlas), 10,71 s. |
| M06 `origin/main` `55898a9` | Copie temporaire du sous-arbre Git et même commande, `GW_DATA_DIR` vers archives locales | 37 réussis, 0 échec, 3 ignorés, 2,46 s. Les quatre tests de figures sont propres à la branche. |
| M04 `8befc1f` | Copie temporaire, pytest avec site-packages additionnels déjà installés, backend Agg | 9 réussis, 0 échec, 0 ignoré, 10,08 s. 18 avertissements de dépréciation, dont Shapely et plugins chargés par l’environnement. |
| M01 `origin/main` | Inspection XLSForm avec `openpyxl`, `python scripts/generer_signalements_test.py --dry-run --nombre 25 --csv <temp>/reports.csv` | 25 lignes fictives. Onglets survey/choices/settings lisibles. Aucun formulaire envoyé. |
| M02 `29ac29a` | Extraction AST des définitions pures `calculer_indice` et `classer` de la cellule 11, calcul direct en mémoire | `(100.0,7)` jour chaud/sec/venteux sans pluie et `(0.0,0)` conditions opposées. Notebook entier non exécuté, présence d’installation, d’authentification et d’écritures ArcGIS. |
| M03 | Recherche des suites et artefacts dans les branches | Aucun livré dans le périmètre. |
| M05 `16a4e24` | Import isolé de `03_carte_risque.py`, pente/exposition, classement, puis `traiter("bargou",bbox)` sur NDVI/MNT/route synthétiques en UTM 32N | Plat 0°, plans 45° et azimuts attendus. Bornes → classes `[1,2,3,4,5,5]`. 15 180 pixels, 64 cellules valides en WGS84, 3 GeoTIFF et 8 lignes de sensibilité d’un niveau. Pas de suite versionnée. |
| M06 notebooks | `nbclient.NotebookClient(...).execute()`, kernel temporaire Python 3.13.5, variables d’environnement et copies de données | 4 exécutions réussies. 01 indexé (8 cellules code), 02 avec AOI canonique (2), 02 après 01 indexé (2), 03 `SYNTHETIC_TEST` (2). Vérification du contenu des sorties après chaque cycle. |

Les deux échecs du premier lancement concernent `test_figure_closed_after_render_failure` et `test_synthetic_burn_exports`. Matplotlib a tenté d’ouvrir Tk et l’environnement a retourné `_tkinter.TclError: Can't find a usable init.tcl`. L’exécution avec Agg les a résolus sans modifier le code. Ce résultat expose une dépendance du rendu au backend disponible.

Hors pytest, `fetch_live(load_settings())` (avec `GW_DATA_DIR` temporaire) a lu une source mise à jour à 16:54:41 UTC et retourné `ok_empty` le 9 décembre à 17:01:00 UTC. Le produit CDSE avant et un point test Open-Meteo d’archive ont répondu. Les deux requêtes sur CDSE après et les deux lectures du WFS M05 ont échoué en connexion. La lecture Git et le fetch ont confirmé les six références locales.

## Procédure sûre M06

Depuis la racine, le dossier temporaire doit être unique, car `pytest --basetemp` réutilise et vide la cible qu’on lui fournit.

```powershell
$env:PYTHON_DOTENV_DISABLED='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTEST_ADDOPTS=''
$env:GW_RUN_LIVE_TESTS='0'
$env:DRY_RUN='true'
$env:MPLBACKEND='Agg'
$env:MPLCONFIGDIR=Join-Path $env:TEMP ('gw-audit-mpl-' + [guid]::NewGuid())
$gwAuditTmp=Join-Path $env:TEMP ('gw-audit-tests-' + [guid]::NewGuid())
Set-Location modules/06-post-incendie-alerte
& ..\..\.venv\Scripts\python.exe -m pytest tests -p no:cacheprovider -ra --basetemp $gwAuditTmp
```

Pour le sous-arbre M04 extrait avec `git ls-tree` et `git show`, le lancement équivalent a utilisé ce répertoire comme CWD et `python -c "import sys; sys.path.append(...); import pytest; raise SystemExit(pytest.main())" tests -p no:cacheprovider -ra --basetemp <temp unique>`. Le site-packages ajouté est celui de `sys.base_prefix/Lib/site-packages` sur Windows.

## Preuves par famille

- M06 distances. `test_distances.py` donne 1 paire à 1 500 m, 1 à 1 999 m, 0 à 2 000 m exactement, 0 à 2 001 m. Plusieurs villages, répétition, CRSs absents, points au-delà des limites et filtre de confiance couverts.
- M06 alertes. `test_alerts.py` couvre reprise d’erreur SMTP, verrouillage SQLite, résultat vide, lots REST simulés, fraîcheur, modes isolés et STARTTLS avant authentification. Connexion et remise SMTP ont leurs preuves en doublures de test. Indisponibilité explicite vérifiée dans le chemin simulé du client et du cycle. Les archives du 3 décembre recèlent un `ok_empty` réel antérieur à l’audit.
- M06 données réelles. `test_real_reference_counts` traite les deux CSV en place sans écriture. Le rejeu des scripts hors pytest et le contrôle des rasters/GeoJSON/CSV fournissent un niveau de preuve supplémentaire. Le rejeu historique répété dans le même espace temporaire donne d’abord 25 simulations puis 25 doublons et 0 nouvel envoi. Notebook 03 émet une simulation et 0 envoi.
- M06 rasters et ArcGIS. Les tests synthétiques couvrent DN/offset, SCL, nodata, dénominateur, exports, grille incompatible, couverture insuffisante, extraction limitée, condition de publication et édition ArcGIS simulée. Le paquet réel M06 a été régénéré et validé localement. Aucun appel d’édition ou de publication n’a été déclenché.
- M04. Les tests couvrent une grille des emprises effectives, labels synthétiques, couverture absente, découpages temporels, métriques indéfinies, WorldCover synthétique et un entraînement/export synthétique de bout en bout. Le rapport de l’auteur consigne une exécution réelle distincte. Le test indépendant 2026 reste indisponible.
- Couverture de code non mesurée. Les tests réseau opt-in, installations depuis un clone neuf, appareils mobiles et scénarios ArcGIS par profil d’audience restent distincts de ces essais.
