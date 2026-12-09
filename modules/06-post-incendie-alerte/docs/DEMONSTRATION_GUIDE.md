# Démonstration académique du module 06

Depuis la racine du dépôt, dans PowerShell. Le calcul utilise les archives FIRMS et les scènes Sentinel-2 déjà disponibles sous `data/06-post-incendie-alerte/raw/`. Le dossier de destination doit être nouveau.

```powershell
Set-Location modules/06-post-incendie-alerte
$py = (Resolve-Path ../../.venv/Scripts/python.exe).Path
$pak = Join-Path $PWD ('outputs/demo-' + [guid]::NewGuid())
& $py -m scripts.demonstrate --package $pak --verify-notebooks
Get-Content (Join-Path $pak 'execution_manifest.json') -Encoding utf8
```

Pour calculer une seule fois avec les commandes Python, omettre `--verify-notebooks`. Utiliser `--source-data <dossier>` si les entrées sont ailleurs. Le script vérifie les empreintes SAFE, copie les intrants en temporaire, génère l’AOI et effectue le bilan et son audit. Les notebooks utilisent un noyau isolé. Deux processus successifs rejouent les alertes historiques dans le même espace SQLite. Les cas synthétiques couvrent 1 500, 1 999, 2 000 et 2 001 m. Le manifeste enregistre les commandes représentées par A, B et C, les empreintes, les versions et les résultats. La démonstration utilise les modes historiques et synthétiques.

| Ordre | Support de présentation | Résultat attendu |
|---|---|---|
| 1 | `firms_zone_summary.csv`, `bargou_event_metadata.json` et `ghabawatch_bargou_aoi.geojson` | 4 362 détections archivées, 107 pour le cas d’étude, méthode de l’emprise traçable |
| 2 | `before_after_comparison.png`, `dnbr_continuous.png`, `valid_pixel_mask.png` | Comparaison avant/après et 95 836 pixels valides |
| 3 | `burn_severity.png`, `severity_area_distribution.png`, `burn_severity_viirs.png`, `burn_statistics.csv` | Six classes indicatives, 2 090,12 ha au seuil dNBR ≥ 0,10 dans l’AOI |
| 4 | `burn_validation.json` | Surface par classe, géométrie, rasterisation inverse et diagnostic de bord |
| 5 | `historical_proximity.png`, `historical_alerts.geojson`, `notification_simulee.txt` | 25 paires historiques, 14 pour Aïn Boussaadia et 11 pour Dhamen El Karoub |
| 6 | `execution_manifest.json`, `publication_manifest.json` | 25 simulations, puis 25 doublons. Aperçus Severity et Villages prêts pour contrôle ArcGIS. |

## Repli hors ligne

Ouvrir le dossier `outputs/demo-verifie/` produit lors de la validation. Présenter les PNG, le CSV et l’exemple de message. Les résultats sont datés du cas d’étude. Le statut de l’estimation, le temps des observations et le badge historique sur la carte sont à conserver à l’écran. Le dossier peut être copié sur le poste de soutenance. Pour vérifier l’intégrité des copies, utiliser les sommes `bundle_sha256` du manifeste.

```powershell
$pak = Join-Path $PWD 'outputs/demo-verifie'
$manifeste = Get-Content (Join-Path $pak 'execution_manifest.json') -Raw -Encoding utf8 | ConvertFrom-Json
foreach ($fichier in $manifeste.bundle_sha256.PSObject.Properties) {
    $empreinte = Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $pak $fichier.Name)
    if ($empreinte.Hash -ne $fichier.Value) { throw "Empreinte différente pour $($fichier.Name)" }
}
```

L’aperçu historique des Alerts est réservé à l’examen local. Le statut de l’intégration institutionnelle est documenté dans le guide ArcGIS. [Rapport de tests](TEST_REPORT.md) · [Guide ArcGIS](ARCGIS_DEPLOYMENT.md)
