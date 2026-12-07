# Formulaire Survey123 — « Signaler un feu »

Fichier : `GW_signaler_feu.xlsx` (format XLSForm, bilingue français / arabe).

## Contenu du formulaire

| Champ | Type | Obligatoire | Rôle |
|---|---|---|---|
| `consigne` | note | — | Rappel : en cas de danger immédiat, appeler le 198 |
| `localisation` | geopoint | oui | Position du feu (carte ou GPS) |
| `type_feu` | choix unique | oui | Fumée, flammes en forêt, flammes dans les cultures, autre |
| `gravite` | choix unique | oui | Petit foyer, feu moyen, grand feu, je ne sais pas |
| `menace_habitations` | choix unique | oui | Habitations ou personnes menacées |
| `date_observation` | date et heure | oui | Rempli automatiquement avec l'heure actuelle |
| `photo` | image | non | Photo du feu |
| `commentaire` | texte | non | Précisions libres |
| `telephone` | texte | non | Pour recontacter la personne (8 à 15 chiffres) |
| `source` | caché | — | Toujours `citoyen` |
| `statut_validation` | caché | — | `en_attente` à l'envoi ; modifié par les agents dans Field Maps |
| `commentaire_agent` | caché | — | Rempli par l'agent forestier |
| `date_validation` | caché | — | Rempli par l'agent forestier |

Les champs cachés ne sont pas visibles par les citoyens. Ils existent dans la couche
pour que les agents puissent valider les signalements dans Field Maps.

## Publier le formulaire

1. Installer **ArcGIS Survey123 Connect** (gratuit, se connecter avec le compte ArcGIS Online).
2. **New Survey › File** et choisir `GW_signaler_feu.xlsx`.
3. Vérifier l'aperçu (changer la langue en arabe dans le menu de l'aperçu).
4. **Publish** : Survey123 crée la couche d'entités hébergée des signalements.
5. Dans ArcGIS Online, renommer la couche `GW_signalement_feux` et la partager dans le groupe « GhabaWatch ».

## Étapes suivantes du module

- Carte Field Maps : afficher la couche et permettre aux agents de modifier
  `statut_validation` (valeurs conseillées : `en_attente`, `valide`, `faux_signalement`).
- Tableau de bord Dashboards des signalements.
- Script de signalements de test dans la zone pilote.
