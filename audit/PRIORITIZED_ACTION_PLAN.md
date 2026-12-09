# Plan d’action priorisé

Les deux P0 empêchent de présenter la chaîne complète. Les huit P1 conditionnent la couverture et la fidélité de la démonstration académique. Les P2 conditionnent la mise en production ou renforcent les garanties techniques. Les P3 étendent le projet après validation.

| ID | Responsable | Action | Constat | Critère de clôture |
|---|---|---|---|---|
| P0-01 | M03 + équipe | Fournir une branche et un scénario intervention/évacuation rejouable avec réseau, points sûrs et localités | Aucun artefact dans les refs examinées | Itinéraires, temps et carte vérifiés ou scénario partiel déclaré |
| P0-02 | M06 | Unifier l’AOI utilisée par 01, 02 et les exports, et verrouiller méthode et empreinte | 01 indexé, cellule 14, change 2 090,12 ha en 2 440,48 ha | Rejouer 01→02 depuis données propres et retrouver l’AOI choisie |
| P1-01 | Équipe Git | Identifier la référence d’intégration et résoudre `.gitignore` avec Hadil | Écarts origin/main et simulation merge-tree | Version de démonstration réunissant les modules approuvés et tests repassés |
| P1-02 | Équipe / ArcGIS | Préparer une carte commune et contrôler accès jury et rôle lecteur | Aucun raccord intermodule vérifié. Accès institutionnel non attesté | Inventaire d’items, métadonnées et accès contrôlés sur une carte unique |
| P1-03 | M01 | Répéter signalement → agent → Dashboard, examiner accès StoryMap et confidentialité | XLSForm avec téléphone. Intégration publique restreinte. Essais locaux fictifs | Validation avec compte jury/agent et vue publique sans données de contact |
| P1-04 | M02 | Rendre la démo météo rejouable sans écriture et faire valider le type de portail | Instant Apps au lieu d’Experience Builder. Étape delete/add | Rejeu local que le jury peut suivre. Portail ou substitution validée |
| P1-05 | M04 | Faire apparaître le caractère expérimental du score et la portée de la validation 2025 | 2/21 positifs détectés, AP 0,000333, test 2026 indisponible | Aucun score présenté comme probabilité. Rapport et carte de démo cohérents |
| P1-06 | M05 | Fournir un kit MNT/NDVI/routes, contrôler le rendu/WFS si requis et corriger la version GeoServer avant son usage connecté | Pas d’intrants ni exports réels dans la branche. GeoServer de secours local | Sortie réelle rejouable ou limite de démo annoncée. Client lisible par le jury |
| P1-07 | M06 | Figer le cache OSM de 60, préparer cartes locales, et distinguer démo historique et flux | 46 objets via export manuel. Lecture VIIRS fraîche et vide. 25 paires historiques vérifiées | Démo des 25 paires et de la simulation avec date/mode visibles |
| P1-08 | Équipe | Récupérer l’énoncé SUP’COM et valider les scénarios obligatoires | Spécification originale absente | Table de correspondance validée, notamment M03, Experience Builder et WFS |
| P2-01 | M02 + administrateur ArcGIS | Remplacer remplacement destructif par mise à jour validée et définir le ciblage du partage | Notebook M02 cellules 13 et 19 | Mise à jour avec validation, contrôle de périmètre et reprise |
| P2-02 | M06 + administrateur ArcGIS | Publier/relier les couches approuvées, puis homologuer SMTP et tâches persistantes | IDs nuls. Envois seulement simulés. Programme d’alerte local | Exécution isolée approuvée, rapprochement SQLite et reprise sur incident |
| P2-03 | M04 + M06 | Valider terrain, spatialisations et temporalités indépendantes | Validation 2025 faible. DNBR indicatif et tronqué | Données témoins, rapport d’incertitude et périmètre documentés |
| P2-04 | Équipe DevOps | Automatiser les suites en environnement verrouillé, scanner dépendances, publier un manifeste de données | Aucune CI, contraintes hétérogènes, moteur graphique dépendant du poste | Rejeu depuis machine neuve et scan daté |
| P2-05 | M01 + M05 + M06 | Protection des contacts, jetons, rôles, CORS, destinations et journaux | Contact XLSForm, WFS par jeton, email paramétrable | Revue d’accès, liste d’autorisation et procédures de rotation |
| P3-01 | Équipe | Ajouter historique de plusieurs événements et suivi de tendances | Un seul cas post-incendie validé techniquement | Démonstrations supplémentaires comparables |

## Ordre d’exécution

1. Récupérer l’énoncé et le livrable d’intervention, puis fixer une référence de démo commune. L’équipe traite les fusions dans une opération distincte.
2. M06 fixe l’AOI et reproduit les statistiques. M05 assemble les entrées. M04 fige un export annoté et les limites du modèle. M01 et M02 répètent depuis un rôle lecteur.
3. Monter une vue cohérente avec dates, légendes et modes visibles. Rejouer le scénario complet dans l’ordre. Si M03 ou les droits restent indisponibles, annoncer une démonstration partielle et montrer les produits locaux vérifiés.
4. Pour l’exploitation, établir les comptes, rôles, destinataires et crédits, sécuriser les mises à jour, puis valider la persistance et la supervision sur un environnement autorisé.
