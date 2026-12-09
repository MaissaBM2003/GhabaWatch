# Déploiement ArcGIS

Les titres ou identifiants issus des README, captures et sorties de notebooks établissent des cibles à vérifier. La configuration M06 conserve `arcgis.group_id` et les trois `item_id` vides. Le rôle étudiant, le lecteur invité et le compte propriétaire ont des droits différents. L’audit repose sur des artefacts locaux et des lectures publiques de métadonnées. Il ne dispose pas d’une session d’organisation authentifiée.

| Module / composant | Titre ou identité déclarée | Source et état de preuve | Points à établir |
|---|---|---|---|
| M01 Survey123 | `GW_signaler_feu`, lien court dans README | XLSForm bilingue inspecté. Forme et service hébergé déclarés dans la documentation. | Vue de soumission, droits ajout uniquement, pièces jointes et visibilité publique réelle. |
| M01 couche et vue | `GW_signaler_feu` et `GW_signalements_vue` | README module. La procédure Survey123 mentionne aussi `GW_signalement_feux`. | Résoudre les noms par ID de couche et vue, confirmer schéma, édition et protection des contacts. |
| M01 carte Field Maps | `GW_carte_agents` | README Field Maps. Affectation au rôle agent et édition déclarées. | ID, réelle disponibilité sur appareil et édition par rôle. |
| M01 carte du tableau | `GW_carte_tableau` | README module. Données attendues depuis la vue. | ID, pop-ups, filtres et droits sur la vue. |
| M01 Dashboard | `GW_tableau_signalements` | Lien versionné dans `dashboard/README.md`. | Statut de métadonnées publiques ci-après, relation au service, filtres, audience. |
| M01 StoryMap | `GhabaWatch — Ensemble contre les feux de forêt` | Lien versionné. Le README constate une restriction pour l’intégration du formulaire. | Contrôler droits lecteurs et fallback vers le formulaire avec un compte jury. |
| M02 délégations | `GW_Delegations_<nom>` | Entrée ArcGIS existante exigée par la cellule 7. OCHA/HDX déclaré. | Version, propriétaire au sens des droits, identifiants stables et CRS. |
| M02 danger | `GW_DangerMeteo_<nom>` | Sorties sauvegardées de la cellule 13 et capture Map Viewer. | Contrôler item, attributs, légende par 5 classes, mise à jour et date effective. |
| M02 carte web | `GhabaWatch - Carte publique` avec suffixe d’auteur | Cellule 17, notebook et capture. Danger et VIIRS. | Lire dépendances, emprise, pop-ups et accès depuis le jury. |
| M02 portail | ArcGIS Instant Apps, modèle Barre latérale | README, lien et `portail.png`. Experience Builder ne figure dans aucun livrable observé. | Valider la substitution ou livrer l’interface explicitement attendue. |
| M02/M06 Living Atlas | `Satellite (VIIRS) Thermal Hotspots and Fire Activity` | Métadonnées publiques du FeatureServer/0. ID confirmé `dece90af1a0242dcbf0ca36d30276aa3`. | La lecture de métadonnées ne démontre pas une collecte régionale fraîche ni l’accessibilité de chaque carte d’équipe. |
| M03 carte d’intervention | Aucune | Aucun artefact de déploiement dans les références. | Carte, sorties de calcul et rôles à fournir. |
| M04 grille IA | `GW_IA_RisqueFeu` et `GW_IA_Observations` | Exports locaux prévus par `export.py`, tests de schéma en synthétique. `verification_reelle.json` indique publication false. | Attribuer l’item au projet et associer date, score et légende. |
| M05 couche WFS | `W_risque_structurel_WFS` d’après URL | URL ArcGIS WFS dans `openlayers/index.html:41`, WFS local via GeoServer. Connexion du jury non attestée. | Lire GetCapabilities et comparer type/axes/attributs, valider CORS, droits et secours. |
| M06 sévérité | `GW_PostFire_Severity` | GeoJSON, définition et manifeste locaux, 3 562 entités valides, clé `gw_key`. | Import et hébergement ArcGIS, métadonnées, couleurs par `severity_code`, pop-ups et partage effectif. |
| M06 villages | `GW_PostFire_Villages` | GeoJSON et définition locale, 60 points reproductibles depuis le cache retenu. | Hébergement, accès lecteur, attribution ODbL, lire depuis Notebook hébergé. |
| M06 alertes | `GW_PostFire_Alerts` | Sorties locales par mode et schéma `publish_arcgis.py`. Le manifeste local inclut Severity et Villages. La SQLite live examinée ne contient aucun enregistrement. | Prouver une couche live autorisée, le mode de publication et une exécution horodatée. Exclure les rejeux d’une couche opérationnelle. |
| M06 ArcGIS Notebook et tâches | Notebook 03, modes live et historique | README et `docs/ARCGIS_DEPLOYMENT.md:47–57` décrivent les tâches, sans preuve d’item ou d’historique hébergé. | Version Python/SIG, ressources, droits, persistance SQLite, crédits, journaux et alertes d’échec. |
| Partagé | Groupe GhabaWatch et carte commune | Les titres du groupe sont cités. Aucun registre complet ou carte de six modules vérifiée. | Identifier le groupe par ID, propriétaires, audience et éléments partagés, puis valider la carte sur un compte lecteur. |

Métadonnées du fournisseur. [Service Living Atlas](https://services9.arcgis.com/RHVPKKiFTONKtxq3/ArcGIS/rest/services/Satellite_VIIRS_Thermal_Hotspots_and_Fire_Activity/FeatureServer/0?f=pjson).

## Métadonnées en lecture seule

| Élément déclaré | ID déclaré | Résultat public |
|---|---|---|
| Dashboard M01 | `ab343bec440241acb1115192258f2fff` | HTTP 200, erreur ArcGIS 403 |
| StoryMap M01 | `162094ff62c34f689f7ba2795dd07cb7` | HTTP 200, erreur ArcGIS 403 |
| Lien Survey123 M01 | `arcg.is/05b1qK0` | HTTP 200 HTML. Accès effectif et identité de l’item non confirmés. |
| Instant Apps M02 | `17f1190174c04bedb033c6d39bcf52cb` | HTTP 200, erreur ArcGIS 403 |
| Carte M02 | `d20eade7e9024577b981e553743362de` | HTTP 200, erreur ArcGIS 403 |
| Danger M02 | `6e86fe6dfea849bd9a4387b4467677ab` | HTTP 200, erreur ArcGIS 403 |
| Living Atlas | `dece90af1a0242dcbf0ca36d30276aa3` | HTTP 200, ID et titre confirmés, Feature Service public |
| WFS M05 | URL de `openlayers/index.html` | GetCapabilities en échec de connexion deux fois |

Les IDs dont la lecture est refusée proviennent du dépôt. Le statut des droits, propriétaires et groupes demande une session institutionnelle.

## Preuves de cycle et de publication M06

`outputs/publication/publication_manifest.json` contient deux couches. L’audit a régénéré le paquet en copie isolée à partir de la sévérité et du cache Overpass. La définition inclut schéma, identifiants stables, emprise et symbologie. Les 3 562 géométries Severity sont valides avec 3 562 clés distinctes. Le jeu Villages comporte 60 éléments en cache et 46 si l’on sélectionne l’export manuel. L’artefact local et les captures éventuelles renseignent la préparation pour Map Viewer. Les IDs d’items d’équipe, publication hébergée et partage par groupe demandent une preuve séparée. Le seul ID confirmé par métadonnées publiques est celui de Living Atlas, confirmé par le service institutionnel de référence.

L’ancienne capture de flux `outputs/alerts/live_dry_run/run_summary.json` mentionne une interrogation du 3 décembre 2026 18:31:32 UTC, source annoncée à 17:59:06 UTC, 0 détection et 60 villages. Elle établit un résultat historique déclaré dans le dossier de travail. La lecture réelle `scripts.download_fires.fetch_live` en dossier temporaire le 9 décembre à 17:01:00 UTC a constaté une mise à jour à 16:54:41 UTC et retourné `ok_empty` avec zéro point. Les autres transitions ont été reproduites par doublures et rejeu. Aucun e-mail réel envoyé. La documentation Esri exige les privilèges de notebook et de tâche selon les rôles. Les notebooks automatisés consomment des crédits selon le runtime et la durée. Le montant effectif dépend du compte et de l’usage. [Planification Esri](https://doc.esri.com/en/arcgis-online/latest/create-maps/prepare-a-notebook-for-automated-execution.html) · [Crédits Esri](https://doc.arcgis.com/en/arcgis-online/reference/credits.htm).
