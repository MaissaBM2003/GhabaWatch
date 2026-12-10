# Tableau de bord — `GW_tableau_signalements`

Lien : https://supcom.maps.arcgis.com/apps/dashboards/ab343bec440241acb1115192258f2fff

Source des données : la vue **`GW_signalements_vue`** (la couche Survey123 d'origine apparaissait comme « Couche inaccessible » dans Dashboards).

## Éléments

| Élément | Réglage |
|---|---|
| En-tête | « GhabaWatch — Signalements citoyens de feux », zone pilote et saison 2026 |
| Indicateur « Signalements » | Nombre total |
| Indicateur « À vérifier » | Filtre `statut_validation = En attente` |
| Indicateur « Feux confirmés » | Filtre `statut_validation = Validé` |
| Carte | `GW_carte_tableau`, légende, vue initiale, zoom |
| Diagramme à secteurs « Type de feu observé » | Catégories : `type_feu` |
| Diagramme de série « Signalements par mois » | `date_observation`, regroupement mensuel |
| Liste « Derniers signalements » | Tri `date_observation` décroissant |

## Actions (filtres croisés)

- **Carte → tous les éléments** : déplacer ou zoomer la carte ne compte que les signalements visibles.
- **Diagramme à secteurs → indicateurs, série, liste et carte** : cliquer sur une part filtre tout le reste.
