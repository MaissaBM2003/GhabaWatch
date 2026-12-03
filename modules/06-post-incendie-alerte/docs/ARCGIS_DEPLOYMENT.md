# Déploiement ArcGIS Online et courriel

## Préparer l’organisation SUP’COM

1. Se connecter à l’organisation institutionnelle. Demander les privilèges de création de contenu, publication de couches hébergées, partage avec le groupe et exécution ou planification de notebooks selon les rôles nécessaires.
2. Renseigner un profil sécurisé dans `ARCGIS_PROFILE` ou un client OAuth approuvé dans `ARCGIS_CLIENT_ID` avec `ARCGIS_URL`. Depuis ArcGIS Notebooks, employer `--home` pour la session `GIS("home")`.
3. Lancer `& $py -m scripts.publish_arcgis --layer Villages --check-access`. Relever l’ID du groupe GhabaWatch et le consigner dans `arcgis.group_id`. Renseigner les `item_id` existants après vérification du propriétaire, du schéma et du groupe. Relancer le contrôle d’accès et examiner la définition affichée par l’aperçu.

```mermaid
flowchart LR
    A[GeoJSON WGS 84] --> B[Aperçu du schéma et de la symbologie]
    B --> C[Vérifier privilèges, groupe et propriétaire]
    C --> D{Item ID configuré}
    D -->|Non| E[Création privée]
    D -->|Oui| F[Mise à jour contrôlée par clés]
    E --> G[Vérification puis partage groupe]
    F --> G
    G --> H[Carte commune GhabaWatch]
```

## Appliquer après autorisation

Préparer le paquet local et examiner les deux aperçus. Les GeoJSON sont en EPSG:4326 et incluent les clés stables `gw_key`. Les fichiers de définition donnent les types, les emprises, les crédits et la symbologie.

```powershell
& $py -m scripts.prepare_publication
& $py -m scripts.publish_arcgis --layer Villages --input outputs/publication/GW_PostFire_Villages.geojson
& $py -m scripts.publish_arcgis --layer Severity --input outputs/publication/GW_PostFire_Severity.geojson
& $py -m scripts.publish_arcgis --layer Villages --check-access
& $py -m scripts.publish_arcgis --layer Severity --check-access
# Après autorisation, pour une nouvelle couche seulement
& $py -m scripts.publish_arcgis --layer Villages --input outputs/publication/GW_PostFire_Villages.geojson --apply
& $py -m scripts.publish_arcgis --layer Severity --input outputs/publication/GW_PostFire_Severity.geojson --apply
# Pour un item existant déjà partagé, après configuration de son item_id et accord
& $py -m scripts.publish_arcgis --layer Severity --input outputs/publication/GW_PostFire_Severity.geojson --apply --update --allow-shared-update

# Le flux d’alertes possède un cycle de publication distinct
& $py -m scripts.publish_arcgis --layer Alerts --apply
# Pour un item déjà partagé, après autorisation explicite
& $py -m scripts.publish_arcgis --layer Alerts --apply --update --allow-shared-update
```

Consigner immédiatement l’ID affiché à la création de chaque item. Si une étape échoue, examiner la couche créée et reprendre via son ID. Les lots d’édition sont transactionnels individuellement. L’outil compare les identifiants et met à jour les lignes existantes. Pour les instantanés Villages et Severity, une révision qui laisserait d’anciennes géométries en place demande une décision de l’équipe. Le flux Alerts accumule les observations. Le module refuse les cibles publiques et les données d’alerte rejouées ou synthétiques lors d’une publication. Les mises à jour de couches configurées requièrent une approbation distincte. Les items et leurs identifiants sont conservés.

Pour un déploiement manuel, utiliser **Contenu → Nouvel élément → Votre appareil** avec le GeoJSON EPSG:4326 produit, choisir **Publier en tant que couche d’entités hébergée**, saisir le titre `GW_PostFire_Severity`, `GW_PostFire_Villages` ou `GW_PostFire_Alerts`, puis ajouter les sources depuis le guide de données. Régler la symbologie Severity sur les valeurs uniques de `severity_code` et utiliser un point bleu pour les villages et orange pour les alertes. Partager uniquement avec le groupe GhabaWatch. Le schéma d’une couche importée manuellement doit être aligné sur celui de l’aperçu, dont `gw_key` unique, avant d’utiliser le script de mise à jour. Pour un item préexistant, passer par son propriétaire et le mécanisme de mise à jour compatible avec son mode de publication. Ajouter les couches par ID à la carte commune depuis Map Viewer, vérifier l’emprise et les pop-ups, puis enregistrer la carte avec les droits de l’équipe. [API Python ArcGIS](https://developers.arcgis.com/python/latest/api-reference/arcgis.features.managers.html) · [Partage par groupe](https://developers.arcgis.com/python/latest/guide/accessing-and-managing-groups/)

## Notebook hébergé

1. Importer `03_fire_alert.ipynb` comme élément Notebook. Déposer `scripts/` et `config/settings.yaml` ensemble dans un dossier persistant du workspace ArcGIS. Définir `GW_MODULE_DIR`, `GW_DATA_DIR` et `GW_OUTPUT_DIR` vers les emplacements persistants accessibles au notebook. Tester leur persistance par deux sessions distinctes.
2. Tester les imports GeoPandas, Shapely ≥ 2, pyproj, requests, PyYAML et python-dotenv dans le runtime sélectionné. Installer les dépendances manquantes avec le mécanisme pris en charge par le runtime. Vérifier le coût et la disponibilité de ce runtime avec l’administrateur.
3. Définir `GW_ARCGIS_VILLAGES_ITEM_ID` pour charger la couche de villages via `GIS("home")`, ou fournir le cache Overpass ou le GeoJSON brut dans l’emplacement de données. Tester le mode `LIVE_DRY_RUN`, l’horodatage de la source et le fichier `run_summary.json`.
4. Définir `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `ALERT_RECIPIENT` et `SMTP_SECURITY` via un mécanisme de secrets approuvé par l’organisation. Vérifier auprès de l’administrateur que le fournisseur autorise la connexion SMTP sortante, puis exécuter un test dédié vers une boîte autorisée. Une exécution `LIVE_SEND` exige `DRY_RUN=false` et `alert_approved=True`. Éviter les secrets dans les cellules, paramètres de tâche, sorties et fichiers partagés.
5. Après validation, ouvrir **Tasks** dans l’éditeur. Créer une tâche avec `alert_mode="LIVE_DRY_RUN"`, vérifier l’horaire en Afrique/Tunis et examiner l’historique, le rapport de santé et les crédits lors des premiers cycles. Confirmer l’autorisation avant de basculer sur `LIVE_SEND` et activer `alert_approved`. Privilégier une exécution à la fois. [Planification ArcGIS Notebooks](https://doc.esri.com/en/arcgis-online/latest/create-maps/prepare-a-notebook-for-automated-execution.html)

## Historique et reprise

La version fournie utilise SQLite sur un chemin persistant. Une transaction réclame l’alerte avant envoi. Les refus SMTP explicites sont réessayés lors d’un cycle suivant, jusqu’à trois tentatives pour une détection dans la fenêtre active. Une coupure ambiguë ou un arrêt après la réservation laisse l’entrée `pending`. Vérifier auprès du prestataire à l’aide du Message-ID stable. Si le prestataire confirme la prise en charge, passer l’état à `sent`. S’il confirme l’absence d’envoi, passer à `failed` avant une reprise. L’acceptation SMTP ne garantit pas la remise en boîte. Avec SQLite, examiner l’état via `SELECT alert_id,state,attempts,updated_at,error FROM alerts;`.

Si le workspace ne persiste pas, la stratégie ArcGIS consiste à créer une **table hébergée privée dédiée** avec index unique sur `alert_id`, `state`, `mode`, `attempts`, `updated_at` et `error`. Remplacer le backend History par des appels `query` et `applyEdits` avec `rollbackOnFailure`, et utiliser une unique tâche active ou un verrou transactionnel externe pour la réclamation. Garder cette table privée même si la couche géographique est partagée. Cette adaptation demande un essai de persistance, concurrence, redémarrage et réconciliation dans le runtime réel.
