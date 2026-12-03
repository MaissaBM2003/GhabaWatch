# État d’implémentation du module 06

## Audit du dépôt

- Branche de travail `feature/post-incendie-alerte`. Distant `origin` vers MaissaBM2003/GhabaWatch. Au premier inventaire, seuls le YAML et le notebook 01 apparaissaient comme fichiers locaux du module. Le commit `213c495` est apparu sur la branche et son suivi distant pendant l’intervention. Les modifications de cette intervention sont restées dans la copie de travail.
- Les deux CSV NASA FIRMS et un GeoJSON de 46 objets OSM étaient présents sous `data/06-post-incendie-alerte/`. Aucune acquisition Sentinel-2 ni archive FIRMS de septembre n’était disponible.
- Windows et Python 3.13.5. `.venv` contient Rasterio, GeoPandas, Shapely, PyProj, pytest, Jupyter, ArcGIS et le reste des dépendances nécessaires. `.venv-1` manque les dépendances SIG et pytest. Les deux environnements ont passé `pip check`. Aucun changement de dépendances communes.
- Le README de la racine concerne le module 01. Git ignore les données et secrets et applique nbstripout aux notebooks. L’exception locale autorise `.env.example`. Le fichier d’exemple contient des paramètres sans secret.
- Les sources publiques fonctionnent après autorisation réseau de lecture. Aucun identifiant CDSE, SMTP ou ArcGIS n’a été fourni pour les opérations authentifiées. Les opérations qui affectent un service tiers exigent les réglages et autorisations décrits dans les guides.

## Matrice de validation

| Exigence | État | Emplacement | Preuve ou blocage |
|---|---|---|---|
| Isolation du module, paramètres centralisés et secrets exclus | IMPLEMENTED AND VERIFIED | `config/`, `.env.example`, `requirements.txt` | Commandes depuis le module, règles Git et résolution des dépendances vérifiées |
| Deux archives FIRMS, inventaire SHA-256, AOI et analyses | IMPLEMENTED AND VERIFIED | Notebook 01, `explore_firms.py`, `download_fires.py` | 4 362 lignes, 143 et 118 détections par zone, 107 type 0 à Bargou |
| Catalogue et inventaire des actifs Sentinel-2 | IMPLEMENTED AND VERIFIED | `download_sentinel2.py` | Requêtes publiques, 38 produits et inventaire des huit fichiers de la paire |
| Téléchargement CDSE authentifié | BLOCKED BY EXTERNAL ACCESS | `download_sentinel2.py` | Transfert codé. Compte ou jeton CDSE requis |
| Calibration, SCL, grille, dNBR, classes et exports | IMPLEMENTED AND VERIFIED | Notebook 02, `preprocess.py`, `compute_dnbr.py`, `classify_severity.py` | Vérifiés par rasters synthétiques étiquetés, GeoTIFF et GeoJSON |
| Bilan dNBR réel et interprétation de la trace | BLOCKED BY EXTERNAL ACCESS | Notebook 02, `run_burn_pipeline.py` | Scènes réelles nécessaires. Aucune surface scientifique produite |
| Acquisition et normalisation OSM | IMPLEMENTED AND VERIFIED | `download_villages.py` | 60 villages et hameaux par Overpass. Import de secours disponible |
| Living Atlas public, santé du flux, projection et pagination | IMPLEMENTED AND VERIFIED | `download_fires.py` | Schéma, fraîcheur et réponse régionale vide vérifiés en direct. Lots non vides et normalisation contrôlés par mocks |
| Proximité inférieure à 2 km et relecture | IMPLEMENTED AND VERIFIED | `detect_nearby_fires.py`, notebook 03 | 25 paires réelles rejouées. Tests 1 500, 1 999, 2 000 et 2 001 m |
| Simulation, TLS simulé et historique durable | IMPLEMENTED AND VERIFIED | `send_alert.py`, `alert_storage.py` | Simulation, tests SMTP simulés et déduplication après redémarrage |
| SMTP réel | BLOCKED BY EXTERNAL ACCESS | Notebook 03 et guide | Prestataire, boîte de test et autorisation requis |
| Aperçu ArcGIS WGS 84, schéma, symbologie et écritures contrôlées | IMPLEMENTED AND VERIFIED | `publish_arcgis.py` | Aperçus sur villages et alertes réels et sévérité synthétique. Écritures contrôlées vérifiées par mock |
| Couches créées, mises à jour et partagées dans l’organisation | BLOCKED BY EXTERNAL ACCESS | `publish_arcgis.py`, guide ArcGIS | Compte et privilèges de l’organisation, groupe et items cibles requis |
| Exécution en notebook hébergé et lecture de villages hébergés | IMPLEMENTED BUT NOT VERIFIED | Notebook 03, `download_villages.py` | Runtime, espace persistant et accès ArcGIS à vérifier |
| Planification opérationnelle | BLOCKED BY EXTERNAL ACCESS | Guide ArcGIS | Exécution de tâches soumise aux privilèges et à l’autorisation de l’organisation |
| Démonstration et documentation française | IMPLEMENTED AND VERIFIED | `README.md`, `docs/`, notebooks | Procédures, schémas, résultats, limites, outline six diapositives et rapport de tests |

Les preuves détaillées figurent dans le [rapport final](FINAL_REPORT.md) et le [rapport de tests](TEST_REPORT.md).
