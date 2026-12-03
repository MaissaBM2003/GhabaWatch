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
& $py -m pip install -r requirements.txt
& $py -m pip check
Copy-Item .env.example .env
# Seulement pour les commandes ArcGIS authentifiées
& $py -m pip install arcgis
```

Dans le dépôt de travail existant, la commande `$py = (Resolve-Path ../../.venv/Scripts/python.exe).Path` sélectionne l’environnement déjà validé. `GW_DATA_DIR` et `GW_OUTPUT_DIR` permettent de placer les données et les sorties dans un espace de travail persistant. Le YAML centralise les zones, dates, seuils, chemins, critères de masquage et identifiants ArcGIS. Les secrets viennent de l’environnement ou du fichier local `.env`.

## Exécution

Depuis le dossier du module, après avoir placé les deux archives d’origine dans `../../data/06-post-incendie-alerte/raw/firms/` :

```powershell
& $py -m scripts.explore_firms
& $py -m scripts.download_sentinel2
& $py -m scripts.download_villages --refresh
& $py -m scripts.run_alert_pipeline --mode HISTORICAL_REPLAY
& $py -m scripts.run_alert_pipeline --mode LIVE_DRY_RUN
& $py -m scripts.run_alert_pipeline --mode SYNTHETIC_TEST
& $py -m scripts.publish_arcgis --layer Villages
& $py -m pytest -q
# Tests publics, sélection explicite
$env:GW_RUN_LIVE_TESTS = '1'
& $py -m pytest -q -m live
Remove-Item Env:GW_RUN_LIVE_TESTS
```

En cas d’accès Overpass indisponible, le module accepte l’export local `raw/osm/villages.geojson` ou un fichier passé à `scripts.download_villages --local`. Le guide de démonstration détaille la procédure Overpass Turbo.

### Acquisition et traitement Sentinel-2

Le catalogue public fournit une liste classée des paires. Le classement privilégie une paire en ligne, une couverture complète, une tuile commune et la proximité de l’événement, puis exploite la nébulosité de la tuile. Le contrôle local SCL intervient au traitement. La paire préliminaire de la tuile 32SNE utilise les scènes du 25 août et du 3 septembre. Le périmètre du feu évoluait encore le 1er septembre et le feu a été signalé comme contenu le 2 septembre. Le contrôle satellitaire des détections en septembre nécessite un extrait FIRMS supplémentaire. [Dépêche TAP du 1er septembre](https://www.tap.info.tn/ar/ويب-سيت-أخر-الأخبار-Portal-Top-Slide/20538035-سليانة-تواصل-جهود) · [Mosaïque FM du 2 septembre](https://www.mosaiquefm.net/mobile/fr/actualite-regional-tunisie/1528989/siliana-l-incendie-du-mont-bargou-sous-controle)

```powershell
$before = 'b761d42a-6f77-425b-8798-a11549a1950b'
$after = '62a854a4-6b40-4aa8-9318-45f6a854e3e2'
& $py -m scripts.download_sentinel2 --download $before $after
# Après contrôle de la taille et configuration du compte CDSE
& $py -m scripts.download_sentinel2 --download $before $after --apply
& $py -m scripts.run_burn_pipeline
& $py -m scripts.publish_arcgis --layer Severity
```

L’aperçu des actifs sélectionnés totalise environ 125 Mo. L’option `--archive` télécharge le produit entier dans un ZIP. Le repli manuel consiste à rechercher les identifiants ou noms de produits dans Copernicus Browser, puis à extraire un SAFE par sous-dossier `raw/sentinel2/fire_01/before` et `after`. En cas de changement de fenêtre, passer `--before AAAA-MM-JJ AAAA-MM-JJ` ou `--after AAAA-MM-JJ AAAA-MM-JJ` avec `--reason 'motif scientifique'`. [Copernicus Browser](https://browser.dataspace.copernicus.eu/) · [API CDSE OData](https://documentation.dataspace.copernicus.eu/APIs/OData.html)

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

Ouvrir les notebooks dans Jupyter avec l’interpréteur du module. Pour un lancement non interactif, depuis le module :

```powershell
& $py -m nbconvert --to notebook --execute notebooks/01_exploration_data.ipynb --output-dir outputs/validation
& $py -m nbconvert --to notebook --execute notebooks/02_burn_severity.ipynb --output-dir outputs/validation
$env:GW_ALERT_MODE = 'HISTORICAL_REPLAY'
& $py -m nbconvert --to notebook --execute notebooks/03_fire_alert.ipynb --output-dir outputs/validation
Remove-Item Env:GW_ALERT_MODE
```

Les exports historiques sont dans `data/06-post-incendie-alerte/processed/`, les sorties de dNBR dans `outputs/burn/` et les alertes dans `outputs/alerts/<mode>/`. Les produits sources, bases SQLite, sorties et secrets restent locaux. La première exécution de 02 requiert une paire réelle ou des entrées de validation explicitement synthétiques.

## Résultats et limites

Les 4 362 lignes FIRMS se répartissent en 2 209 NOAA-20 et 2 153 NOAA-21. Les zones pilotes comptent 143 détections à Jendouba nord et 118 à Jebel Bargou. La sélection Bargou compte 107 points de type 0. La chronologie publiée corrobore l’événement et la date d’extinction reste inconnue. Les résultats Sentinel-2 opérationnels et les opérations ArcGIS authentifiées dépendent encore de l’accès externe.

- [Sources et provenance](docs/DATA_SOURCES.md)
- [Méthodologie et limites scientifiques](docs/METHODOLOGY.md)
- [Déploiement ArcGIS et SMTP](docs/ARCGIS_DEPLOYMENT.md)
- [Démonstration et plan de présentation](docs/DEMONSTRATION_GUIDE.md)
- [Rapport final](docs/FINAL_REPORT.md) et [preuves de tests](docs/TEST_REPORT.md)
- [Matrice de validation](docs/IMPLEMENTATION_STATUS.md)
