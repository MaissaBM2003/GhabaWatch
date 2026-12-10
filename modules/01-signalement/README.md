# Module 1 — Signalement citoyen et sensibilisation

Ce module couvre toute la chaîne « citoyen → agent → suivi » de GhabaWatch :

1. **Le citoyen signale** un feu avec un formulaire Survey123 bilingue (FR / AR).
2. **L'agent forestier vérifie** sur le terrain avec Field Maps et classe le signalement (« Validé » ou « Faux signalement »).
3. **Les responsables suivent** la situation sur un tableau de bord ArcGIS Dashboards.
4. **Le public est sensibilisé** grâce à une StoryMap qui rassemble formulaire, carte, tableau de bord et bons gestes.

## Éléments ArcGIS Online (organisation SUP'COM, compte `supcom4`)

| Élément | Type | Rôle | Partage |
|---|---|---|---|
| `GW_signaler_feu` | Formulaire Survey123 | Saisie des signalements | Organisation (ajout uniquement) |
| `GW_signaler_feu` | Couche d'entités hébergée | Données source | Propriétaire |
| `GW_signalements_vue` | Vue de couche | Lecture pour le tableau de bord | Organisation |
| `GW_carte_agents` | Carte web | Validation terrain (Field Maps) | Propriétaire |
| `GW_carte_tableau` | Carte web | Carte du tableau de bord et de la StoryMap | Organisation |
| `GW_tableau_signalements` | Dashboard | Suivi en temps réel | Organisation |
| `GhabaWatch — Ensemble contre les feux de forêt` | StoryMap | Sensibilisation | Organisation |

## Liens

- Formulaire : https://arcg.is/05b1qK0
- Tableau de bord : https://supcom.maps.arcgis.com/apps/dashboards/ab343bec440241acb1115192258f2fff
- StoryMap : https://storymaps.arcgis.com/stories/162094ff62c34f689f7ba2795dd07cb7

## Contenu du dossier

| Dossier | Contenu |
|---|---|
| `survey123/` | Formulaire XLSForm `GW_signaler_feu.xlsx` et sa documentation |
| `fieldmaps/` | Configuration de la carte des agents |
| `dashboard/` | Composition et filtres du tableau de bord |
| `storymap/` | Plan de la StoryMap et sources |
| `scripts/` | `generer_signalements_test.py` (données de démo) et `sync_survey.ps1` |

## Données de test

`scripts/generer_signalements_test.py` crée des signalements fictifs (commentaire préfixé `TEST - `) sur 10 sites forestiers de Jendouba nord et du Jebel Bargou, de juin à août 2026.

```bash
python scripts/generer_signalements_test.py --dry-run          # aperçu sans rien envoyer
python scripts/generer_signalements_test.py --nombre 25        # création
python scripts/generer_signalements_test.py --supprimer        # suppression des données TEST (demande confirmation)
```

Le mot de passe est demandé au clavier (`getpass`) : il n'est jamais écrit dans le code ni dans le dépôt.

> À faire avant la démo finale : supprimer les données TEST avec `--supprimer`.
