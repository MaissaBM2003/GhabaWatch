# GhabaWatch · Module 06
## Bilan post-incendie et alerte automatique

Prototype SUP’COM pour analyser des changements de réflectance à Jebel Bargou et détecter des couples point chaud–village à moins de 2 km. Le cas d’étude retenu correspond aux détections VIIRS du 27 au 31 août 2026. L’analyse de proximité couvre deux zones pilotes.

| Secteur | Longitudes E | Latitudes N |
|---|---|---|
| Jendouba nord | 8,55 à 9,05 | 36,55 à 37,00 |
| Jebel Bargou | 9,45 à 9,75 | 35,95 à 36,20 |

Les échanges géographiques utilisent WGS 84 (EPSG:4326). Les grilles, superficies et distances utilisent UTM 32N (EPSG:32632).

```mermaid
flowchart LR
    F[NASA FIRMS] --> E[Exploration et zone de recherche]
    E --> S[Sentinel-2 L2A]
    S --> D[NBR, dNBR et classes]
    O[OpenStreetMap] --> P[Proximité]
    V[VIIRS Living Atlas] --> P
    F -->|Relecture| P
    P --> H[Historique SQLite et courriel]
    D --> A[ArcGIS Online]
    P --> A
    O --> A
```

## Installation PowerShell

Depuis la racine du dépôt, l’environnement dédié évite de modifier les dépendances communes. La validation a été effectuée avec Python 3.13.5 sous Windows. Le SDK ArcGIS est facultatif pour les calculs et l’aperçu.

```powershell
Set-Location modules/06-post-incendie-alerte
py -3.13 -m venv .venv-module06
$py = (Resolve-Path ./.venv-module06/Scripts/python.exe).Path
& $py -m pip install -r requirements.lock-win-py313.txt
& $py -m pip check
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Seulement pour les commandes ArcGIS authentifiées
& $py -m pip install arcgis
```

Dans le dépôt de travail existant, `$py = (Resolve-Path ../../.venv/Scripts/python.exe).Path` sélectionne l’environnement déjà validé. Le verrou couvre les dépendances locales de calcul et de test sur Windows x64, Python 3.13.5. Sur une autre plateforme, partir de `requirements.txt` et vérifier les versions et la suite. Le SDK ArcGIS est géré séparément. `GW_DATA_DIR` et `GW_OUTPUT_DIR` isolent les données et les sorties. Le YAML centralise les paramètres scientifiques et les cibles ArcGIS. Les secrets sont injectés par l’environnement ou un fichier local `.env` exclu par Git.

## Exécution

Depuis le dossier du module, le parcours de démonstration utilise les archives FIRMS et les SAFE locaux. Il crée un espace temporaire et un dossier de livrables choisi par l’utilisateur.

```powershell
$pak = Join-Path $PWD ('outputs/demo-' + [guid]::NewGuid())
& $py -m scripts.demonstrate --package $pak --verify-notebooks
```

Le rejeu historique vérifie l’instantané versionnable de 60 points OSM normalisés et ignore le cache live. `--villages <export>` sélectionne explicitement un autre jeu pour une étude. En mode live, l’item hébergé contrôlé, le cache Overpass ou l’export local fournissent les villages. `--refresh-villages` effectue un rafraîchissement live explicite. [Données](docs/DATA_SOURCES.md) · [Démonstration](docs/DEMONSTRATION_GUIDE.md)

### Validation et cartographie Sentinel-2

Le bilan réel utilise Sentinel-2C du 25 août et Sentinel-2A du 3 septembre 2026, tuile 32SNE. Les deux produits L2A sont disponibles dans les dossiers locaux `raw/sentinel2/fire_01/before` et `after`. Le feu a été signalé comme contenu le 2 septembre. [Mosaïque FM du 2 septembre](https://www.mosaiquefm.net/mobile/fr/actualite-regional-tunisie/1528989/siliana-l-incendie-du-mont-bargou-sous-controle)

```powershell
# Vérification et figures à partir des produits locaux existants
& $py -m scripts.audit_burn
& $py -m scripts.burn_figures
& $py -m scripts.prepare_publication
& $py -m scripts.publish_arcgis --layer Severity --input outputs/publication/GW_PostFire_Severity.geojson
& $py -m scripts.publish_arcgis --layer Villages --input outputs/publication/GW_PostFire_Villages.geojson
```

Pour calculer dans un nouveau workspace, lancer `& $py -m scripts.explore_firms`, puis `& $py -m scripts.run_burn_pipeline` et `& $py -m scripts.audit_burn`. Le notebook 01 utilise la même fonction. Chaque calcul vérifie l’événement, les CSV et l’empreinte de l’AOI. Pour réviser volontairement l’emprise, conserver le dossier de référence, préparer un workspace distinct et exécuter `& $py -m scripts.explore_firms --regenerate-aoi`. Relancer tous les produits dépendants. Le catalogue `scripts.download_sentinel2` reste disponible pour étudier une autre paire. [Copernicus Browser](https://documentation.dataspace.copernicus.eu/Applications/Browser.html) · [API CDSE OData](https://documentation.dataspace.copernicus.eu/APIs/OData.html)

Pour des bandes analytiques exportées manuellement, ajouter un fichier `acquisition.json` dans chaque dossier. Exemple de structure à renseigner avec la provenance réelle :

```json
{
  "product_id": "<identifiant du produit>",
  "acquisition_utc": "<date et heure ISO 8601 avec Z>",
  "source": "<service, version et provenance>",
  "units": "reflectance",
  "bands": {"B8A": "nir.tif", "B12": "swir.tif", "SCL": "scl.tif"}
}
```

Employer `reflectance` uniquement pour des bandes déjà calibrées en unités physiques. Pour des valeurs numériques brutes entières, employer `dn` et ajouter `quantification` ainsi que `offsets` pour B8A et B12, d’après les métadonnées du produit. Les fichiers SCL conservent leurs classes entières.

### Notebooks

Ouvrir les notebooks dans Jupyter avec l’interpréteur du module et des chemins de démonstration isolés. Définir `GW_DATA_DIR` vers une copie des entrées et `GW_OUTPUT_DIR` vers un nouveau dossier. Exécuter 01 puis 02, et choisir `HISTORICAL_REPLAY` ou `SYNTHETIC_TEST` dans les paramètres de 03. Le parcours automatisé emploie `nbclient` et vérifie aussi la répétition de 01 → 02.

Les exports historiques sont dans `data/06-post-incendie-alerte/processed/`, les sorties dNBR et six figures dans `outputs/burn/`, et les alertes dans `outputs/alerts/<mode>/`. Les produits sources, bases SQLite, sorties et secrets restent locaux. Pour isoler une réexécution du notebook 02, définir `$env:GW_OUTPUT_DIR = (Join-Path $PWD 'outputs/validation/real_notebook')`, puis retirer cette variable. Les figures sont rendues en mémoire, écrites dans des fichiers temporaires et remplacées une fois le fichier fermé. Si un PNG de destination est bloqué, le journal signale le dossier alternatif et le notebook affiche les chemins effectivement enregistrés. La carte VIIRS utilise le CSV du notebook 01.

## Résultats et limites

Les 4 362 lignes FIRMS se répartissent en 2 209 NOAA-20 et 2 153 NOAA-21. La sélection Bargou compte 107 points de type 0. Sur 96 138 pixels dans l’AOI, 95 836 sont valides aux deux dates (99,685868 %). Les 3 833,44 ha classés comprennent **2 090,12 ha de changement potentiellement associé au feu** (dNBR ≥ 0,10), dont **1 290,44 ha** de sévérité indicative modérée forte ou forte. Ces estimations satellitaires demandent une validation indépendante pour établir une superficie brûlée officielle. Les aperçus ArcGIS des deux couches ont été validés localement. La publication et le test SMTP nécessitent une autorisation.

- [Sources et provenance](docs/DATA_SOURCES.md)
- [Méthodologie et limites scientifiques](docs/METHODOLOGY.md)
- [Déploiement ArcGIS et SMTP](docs/ARCGIS_DEPLOYMENT.md)
- [Démonstration et plan de présentation](docs/DEMONSTRATION_GUIDE.md)
- [Rapport final](docs/FINAL_REPORT.md) et [preuves de tests](docs/TEST_REPORT.md)
- [Matrice de validation](docs/IMPLEMENTATION_STATUS.md)
- [Clôture post-audit](docs/POST_AUDIT_REMEDIATION.md)
