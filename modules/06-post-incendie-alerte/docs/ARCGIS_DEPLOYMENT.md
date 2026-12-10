# Déploiement institutionnel du module 06

## Aperçus et vérification manuelle

Le paquet `outputs/demo-verifie/` contient `GW_PostFire_Severity.geojson` (3 562 polygones) et `GW_PostFire_Villages.geojson` (60 points), leurs schémas, définitions, aperçus et sommes SHA-256. La sévérité est en six couleurs identiques aux figures, sans contour visible. Les pop-ups recommandées donnent dates et superficie pour Severity, nom, zone, identifiant et source pour Villages. L’aperçu des 25 Alerts historiques a un fichier distinct.

```powershell
$py = (Resolve-Path ../../.venv/Scripts/python.exe).Path
$pak = Join-Path $PWD 'outputs/demo-verifie'
& $py -m scripts.publish_arcgis --layer Severity --input (Join-Path $pak 'GW_PostFire_Severity.geojson')
& $py -m scripts.publish_arcgis --layer Villages --input (Join-Path $pak 'GW_PostFire_Villages.geojson')
& $py -m scripts.publish_arcgis --layer Alerts --input (Join-Path $pak 'historical_alerts.geojson') --allow-replay
```

1. Dans ArcGIS Online SUP’COM, confirmer l’organisation active. Ouvrir **Groupes → GhabaWatch** et relever l’identifiant du groupe à partir de sa page, après contrôle du propriétaire et des utilisateurs.
2. Dans **Contenu → Mon organisation**, rechercher les titres exacts `GW_PostFire_Severity`, `GW_PostFire_Villages` et `GW_PostFire_Alerts`. Pour chaque résultat, ouvrir sa page. Vérifier item ID, propriétaire, type **Feature Layer (hosted)**, service, géométrie, champs, `gw_key` et nombre d’entités. Les 3 562 polygones et 60 points sont les références locales. Le nombre d’alertes live dépend du flux.
3. Ouvrir **Partager** et vérifier que le groupe destinataire est GhabaWatch. Dans **Map Viewer**, ouvrir la carte commune en tant que lecteur, et relever les IDs et les URL des sous-couches réellement présentes. Lire les pop-ups et les légendes en mode consultation. Une capture de Map Viewer seule établit une prévisualisation.
4. Renseigner dans la copie de déploiement du YAML uniquement les IDs vérifiés. Si un titre a plusieurs correspondances, demander au propriétaire de désigner l’item institutionnel. Utiliser le profil ArcGIS autorisé ou `GIS("home")` côté Notebook. Le contrôle local d’accès après configuration est `& $py -m scripts.publish_arcgis --layer Villages --check-access`.
5. Après autorisation d’écriture, l’administrateur utilise l’item existant, applique les champs, la symbologie de `*.definition.json` et les pop-ups de `*.preview.json`, partage avec le groupe et vérifie sur une session lecteur. Pour un item dont l’absence a été vérifiée, l’interface **Contenu → Nouvel élément → Votre appareil → Publier** accepte le GeoJSON de Severity ou de Villages. Vérifier les types et l’unicité de la clé avant toute utilisation par la CLI. Avec la CLI, une création exige `--apply --create` et une mise à jour `--apply --update` avec un ID. Une cible partagée exige aussi `--allow-shared-update`. La CLI vérifie propriétaire, schéma, groupe et correspondances existantes. [Gestion du partage Esri](https://developers.arcgis.com/python/latest/api-reference/arcgis.gis.toc.html)
6. Pour Alerts, utiliser un résultat live récent dont le résumé et le GeoJSON correspondent. Les modes historique et synthétique sont rejetés côté écriture. La publication automatique requiert une orchestration distincte autorisée avec un item identifié et un contrôle de récupération après échec.

## Contrôle du transport SMTP

Injecter `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_SECURITY`, `ALERT_RECIPIENT` et `ALERT_APPROVED_RECIPIENTS` par l’environnement ou un coffre de secrets. Utiliser un nom d’hôte, une adresse d’expédition contrôlée et une seule boîte test présente dans la liste d’adresses approuvées. Choisir `starttls` sur le port défini par le prestataire (587 par défaut) ou `tls` (465 par défaut). Le contrôle de configuration est local.

```powershell
& $py -m scripts.send_alert --check
```

Après accord explicite pour un **message technique unique**, confirmer la boîte et le filtrage SMTP sortant avec le responsable. Exécuter les commandes ci-dessous depuis le dossier du module. Vérifier ensuite la remise auprès du destinataire avec le Message-ID d’exécution.

```powershell
$env:DRY_RUN = 'false'
try {
    & $py -m scripts.send_alert --send-test --approve-email
} finally {
    $env:DRY_RUN = 'true'
}
```

Une coupure après l’appel au transport peut être ambiguë. Consulter le journal SMTP avec le Message-ID avant de relancer. Dans le flux d’alertes, SQLite réclame atomiquement une alerte par clé. Les refus temporaires peuvent être repris jusqu’à trois tentatives tant que le point reste dans la fenêtre. Les refus définitifs passent à `rejected`. Les arrêts après réclamation et les résultats ambigus restent `pending` jusqu’à réconciliation. Examiner la base en lecture seule avec `SELECT alert_id,state,attempts,updated_at,error FROM alerts;`. Conserver la base et les traces du prestataire, puis faire réconcilier une entrée par le responsable après confirmation de sa remise ou de son absence de prise en charge.

## Préparation du notebook hébergé

L’archive locale `outputs/notebook03-arcgis.zip` contient le notebook, dix scripts, le YAML, les deux fichiers du jeu OSM dérivé et la liste des dépendances. Régénération locale depuis le module.

```powershell
$zip = Join-Path $PWD ('outputs/notebook03-' + [guid]::NewGuid() + '.zip')
& $py -m scripts.hosted_preflight --bundle $zip
```

1. Obtenir les privilèges de création, d’exécution de notebooks et de tâches, ainsi que le budget de crédits du runtime. L’organisation choisit le runtime compatible et vérifie sa version réelle. Le code demande Python ≥ 3.11, les dépendances de `requirements-hosted.txt`, SQLite et l’API ArcGIS fournie par Esri. L’équipe a vérifié le précontrôle sur le Windows local avec l’API ArcGIS 2.4.4. [Créer un Notebook](https://doc.arcgis.com/en/arcgis-online/create-maps/create-a-notebook.htm) · [Crédits](https://doc.arcgis.com/en/arcgis-online/reference/credits.htm)
2. Après autorisation, déposer le contenu du ZIP dans un dossier privé, par exemple `/arcgis/home/ghabawatch06`, et importer `notebooks/03_fire_alert.ipynb` comme item. Définir `GW_MODULE_DIR=/arcgis/home/ghabawatch06`, `GW_DATA_DIR=/arcgis/home/ghabawatch06/workspace/data` et `GW_OUTPUT_DIR=/arcgis/home/ghabawatch06/workspace/out`. Configurer `GW_ARCGIS_VILLAGES_ITEM_ID` avec l’item vérifié et accessible au compte exécutant. Le jeu historique inclus requiert les archives FIRMS en cas de rejeu sur le runtime. [Workspace Esri](https://doc.arcgis.com/en/arcgis-online/create-maps/work-with-content-in-a-user-workspace.htm)
3. Dans une cellule de préparation du workspace privé, ajouter ce dossier Python au chemin d’import et lancer le précontrôle.

```python
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(os.environ["GW_MODULE_DIR"])))
from scripts.hosted_preflight import check
check("write", require_arcgis=True)
```

4. Redémarrer le noyau, répéter la préparation avec `check("verify", require_arcgis=True)` et vérifier que le chemin est accessible depuis une exécution planifiée distincte. Le marqueur est dans une base de contrôle séparée. Si le runtime ne persiste pas SQLite entre tâches, il faut un backend durable avec clé unique et réclamation transactionnelle avant d’activer l’envoi.
5. Exécuter 03 en `LIVE_DRY_RUN`, `alert_approved=False` et `DRY_RUN=true`. Vérifier l’accès Villages, la dernière mise à jour VIIRS, le résumé et les journaux. Avec autorisation de créer une tâche, ouvrir **Tasks → Create task**, configurer un seul cycle actif, renseigner le fuseau Afrique/Tunis et `alert_mode=LIVE_DRY_RUN`. Examiner l’historique des premiers cycles, leurs journaux, la persistance et la consommation réelle avant toute demande de bascule. [Tâches Esri](https://doc.esri.com/en/arcgis-online/latest/create-maps/prepare-a-notebook-for-automated-execution.html)

À la clôture locale, l’organisation et les items d’équipe restent à inspecter avec une session autorisée. Le test du transport réel, la validation de persistance hébergée et l’exécution planifiée restent à réaliser.
