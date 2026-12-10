# Préparation de la démonstration

L’exercice d’audit a utilisé les branches et entrées existantes. Les scénarios ci-dessous sont des procédures de répétition. Pour M06, lancer les commandes depuis le répertoire du module et pointer `GW_DATA_DIR` et `GW_OUTPUT_DIR` vers des copies isolées hors des livrables de référence. Définir `MPLBACKEND=Agg` et vérifier le kernel avant les notebooks.

| Scénario | Prérequis | Commande / interface | Attendu | Résultat observé | Blocage et repli hors ligne |
|---|---|---|---|---|---|
| Signalement citoyen | XLSForm, Survey123 déployé, rôle test | Survey123 et `python scripts/generer_signalements_test.py --dry-run --nombre 25 --csv <temp>/reports.csv` | Une soumission isolée, coordonnées et statut initial | XLSForm inspecté, 25 rapports fictifs exportés | Compte lecteur/écriture requis. Repli XLSForm et CSV synthétique. |
| Voir l’incident et sa validation | Vue sécurisée, Field Maps, Dashboard | Carte agent et Dashboard depuis le rôle prévu | Incident visible, contrôle agent et indicateurs synchronisés | Procédure documentée. Dashboard 403 anonyme. | Vérifier ID/partage/permissions de la vue. Repli présentation du scénario avec CSV fictif. |
| Danger quotidien | Open-Meteo, sept délégations et couche valide | Notebook M02, cellules 9–11 uniquement après avoir isolé les entrées. Interface Instant Apps pour le rendu. | Indice 0–100 et date mise à jour | 0 et 100 sur fixtures. Cas archivé présent, sonde Open-Meteo OK | Rejeu des cellules pures avec entrées figées. Capture datée hors ligne. |
| Carte de score IA | CLI M04 et exports ou données de test | `python -m risque_ia --help`, `01_demonstration.ipynb` après revue des entrées, ou tests offline | Grille datée et score relatif | 9 tests réussis. Export synthétique vérifié. Test réel 2026 absent | À défaut de paquet réel, afficher le score synthétique et citer le bilan 2025. |
| Risque structurel | NDVI, MNT, routes, OpenLayers | `python scripts/03_carte_risque.py`, client et WFS contrôlés | Classification et carte 500 m | Traitement synthétique, 64 polygones et 3 GeoTIFF | Données réelles et WFS à vérifier. Montrer sorties synthétiques et leur légende. |
| Itinéraires et accessibilité | Graphe, villages, points sûrs/coûts et carte | Interface ou script M03 à fournir | Itinéraires plausibles sous fermeture et temps d’accès | Aucun livrable | Démo de ce scénario impossible à partir du clone. Signaler explicitement ce point. |
| Sentinel-2 avant/après | Deux SAFE locaux, AOI canonique | `python -m scripts.explore_firms` puis notebook 02 ou `python -m scripts.run_burn_pipeline` et `python -m scripts.audit_burn` | Carte, tableau et empreintes cohérents | 3 562 polygones et 2 090,12 ha dNBR ≥0,10 reproduits | Corriger ou isoler 01 indexé. Repli cartes PNG/GeoTIFF/CSV et provenance d’AOI. |
| Proximité historique | Archives FIRMS et cache Overpass de 60 | `python -m scripts.run_alert_pipeline --mode HISTORICAL_REPLAY` | 25 paires et idempotence | 25 paires, 14+11, puis 25 doublons au deuxième cycle | Actualité du cache lors de la démo. Repli GeoJSON et résumé horodatés. |
| Notification simulée | Dossier SQLite de test vierge | `python -m scripts.run_alert_pipeline --mode SYNTHETIC_TEST --synthetic-distance 1500` ou notebook 03 en mode explicite | Un message simulé, aucun SMTP | Notebook vérifié, une simulation. Limites 1 999/2 000/2 001 m vérifiées | Réutiliser la trace d’exécution et les GeoJSON si le kernel manque. |
| Livraison réelle | SMTP autorisé et boîte de validation, source et outil de traçabilité | Procédure institutionnelle à approuver hors audit | Preuve d’acceptation et réception | TLS testé sur doublure. Aucune remise réelle documentée | En démo, utiliser la simulation et lire le résultat attendu. |
| Portail public | Accès jury, appli et carte autorisées | Lien Instant Apps M02 ou Experience Builder si requis | Carte date/VIIRS et légende | Captures et artefacts. Items M02 403 anonymes | Présenter la capture datée si pas d’accès, expliquer la couverture. |
| Carte commune | Groupe, droits lecteurs, IDs, symbologie et liens | ArcGIS Map Viewer | Couches des six modules chargées et datées | Aucune carte de six modules attestée | Annoncer non intégré. Composer le support avec produits locaux et état de preuve. |
| Rafraîchissement | Notebook hébergé, tâches, secrets, crédits, journaux | Historique des tâches et métriques de fraîcheur | Mise à jour visible à la date et alerte d’échec | Lecture du 9 décembre, 17:01 UTC, source fraîche et 0 détection. Aucune tâche hébergée attestée. | Exécuter un rejeu local horodaté et distinguer artefact historique du flux live. |

## Séquence minimale

1. Figer une version réunissant les contributions validées et récupérer le cahier des charges et le trajet M03, avec attribution et preuve.
2. Fixer une AOI et une date de cas d’étude. Tester 01 → 02 et le paquet de données local avant la soutenance. Étiqueter toute valeur spectrale, score, anomalie ou simulation avec sa nature et sa date.
3. Choisir une carte consultable par le jury et contrôler chaque source par rôle. Rassembler les exports de substitution et les attributions.
4. Répéter dans un environnement de lecture ou hors ligne, sur le poste prévu. Si une condition majeure reste ouverte, diffuser le périmètre exact de la démonstration partielle.

[Plan d’action](PRIORITIZED_ACTION_PLAN.md) · [Architecture](ARCHITECTURE_AUDIT.md) · [Audit ArcGIS](ARCGIS_DEPLOYMENT_AUDIT.md).
