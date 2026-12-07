# Field Maps — carte des agents

Carte web : **`GW_carte_agents`** (couche `GW_signaler_feu`).

## Symbologie (champ `statut_validation`)

| Valeur | Signification |
|---|---|
| En attente | Signalement citoyen à vérifier |
| Validé | Feu confirmé sur le terrain |
| Faux signalement | Fausse alerte |

## Formulaire de l'agent (Map Viewer → Formulaires)

- Champs citoyens (type de feu, ampleur, menace, date, photo, commentaire) en **lecture seule**.
- Champs modifiables par l'agent : `statut_validation`, `commentaire_agent`, `date_validation`.

## Utilisation

1. Ouvrir ArcGIS Field Maps avec le compte de l'équipe.
2. Ouvrir la carte `GW_carte_agents`.
3. Toucher un point orange, se rendre sur place, puis passer le statut à « Validé » ou « Faux signalement ».
4. Le point change de couleur et le tableau de bord se met à jour.
