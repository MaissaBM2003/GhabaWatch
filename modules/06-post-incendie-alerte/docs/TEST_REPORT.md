# Rapport de tests · Module 06

Validation du 3 décembre 2026 sous Windows, avec CPython 3.13.5, pytest 9.2.0, Rasterio 1.5.2, GeoPandas 1.2.1, Shapely 2.2.0, PyProj 3.8.0 et NumPy 2.4.6, dans `.venv`.

| Vérification exécutée | Résultat |
|---|---|
| `python -m pytest -q --tb=short --basetemp <dossier unique dans outputs/validation>` | 41 réussis, 0 échec, 3 tests réseau ignorés par défaut |
| `python -m pip check` | Aucune dépendance incohérente |
| Notebook 02 via nbconvert, SAFE locaux | Deux exécutions complètes dans le même dossier isolé. 95 836 pixels valides et six figures. Les 11 fichiers scientifiques reproduits ont les mêmes SHA-256 que les originaux |
| Notebook 01 via nbconvert | 4 362 lignes FIRMS, 107 détections de type 0 dans la sélection Bargou |
| Notebook 03 via nbconvert, relecture | 25 paires simulées avec les données FIRMS et le cache OSM réels |
| Notebook 03 via nbconvert, cas synthétique | Une paire à 1 500 m. La suite pytest couvre 1 999 m, 2 000 m, 2 001 m et les doublons |
| `python -m scripts.audit_burn --input outputs/burn` | Huit fichiers source vérifiés par SHA-256. Masque, NBR, dNBR, CSV et superficies des 3 562 géométries cohérents. Aucun pixel différent après rasterisation des vecteurs |
| `python -m scripts.burn_figures --input outputs/burn` | Six PNG réexportés. Les empreintes des GeoTIFF, du GeoJSON et du CSV existants sont inchangées |
| `python -m scripts.prepare_publication` puis aperçus ArcGIS | 3 562 polygones de sévérité et 60 localités, WGS 84, champs déclarés et clé `gw_key` unique pour chaque couche |

## Diagnostic Windows

Le fichier `before_after_comparison.png` existant était un fichier ordinaire et acceptait une ouverture exclusive en lecture-écriture lors du contrôle. Aucun verrou persistant n’a été constaté. Sur un fichier de test maintenu ouvert en exclusivité, l’ancien export direct a échoué avec `PermissionError: [Errno 13]`. La tentative de remplacement atomique a reçu `[WinError 5]`. Le mécanisme a signalé le blocage, préservé le fichier verrouillé et enregistré l’ensemble dans un dossier frère.

Le test pytest injecte séparément `OSError: [Errno 22]` pendant le remplacement. Il vérifie la conservation de l’original, les chemins de repli et le nettoyage du fichier temporaire. Des tests couvrent aussi l’échec des deux destinations et la fermeture de la figure après une erreur de rendu. L’origine exacte de l’Errno 22 initial n’a pas été reproduite.

## Périmètre

Les trois tests réseau opt-in avaient réussi lors de la validation initiale. Cette révision a exécuté la suite locale, les régressions des notebooks et les aperçus de publication. Les avertissements Windows de l’infrastructure Jupyter et ZeroMQ n’ont pas empêché l’exécution. Les notebooks exécutés et les preuves locales sont dans `outputs/validation/`.

Les scènes existantes ont été réutilisées. La publication ArcGIS, le partage, la planification et les courriels réels restent à tester après autorisation.
