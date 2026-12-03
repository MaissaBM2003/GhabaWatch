# État d’implémentation du module 06

## Audit initial

Branche `feature/post-incendie-alerte`, distant `origin` vers MaissaBM2003/GhabaWatch. Deux fichiers locaux préexistants dans le module, le YAML et le notebook FIRMS. Les autres fichiers suivis appartiennent au tronc commun et au module 01. Les CSV NOAA-20/21 et un export Overpass Turbo de 46 objets sont présents dans `data/`. Aucun produit Sentinel-2 local.

Windows et Python 3.13.5. `.venv` comprend Rasterio, GeoPandas, Shapely, PyProj, pytest, ArcGIS et Jupyter. `.venv-1` manque les dépendances géospatiales et pytest. Les deux environnements passent `pip check`. Aucun nom de variable d’authentification CDSE, SMTP ou ArcGIS détecté. Le notebook initial contient les traitements FIRMS en cellule, et le YAML ne couvre que les paramètres de base.

Git ignore les données et les secrets. Le filtre nbstripout s’applique aux notebooks. Les dépendances du module sont isolées dans son dossier. Le service Living Atlas est documenté publiquement. Les appels depuis PowerShell ont échoué au premier essai.

| Exigence | État initial | Emplacement | Preuve ou blocage |
|---|---|---|---|
| Archives FIRMS | Notebook exploratoire | notebooks/01 | Deux CSV locaux |
| Sentinel-2 et dNBR | À réaliser | scripts/ | Imagerie absente |
| Villages | Export brut présent | data/raw/osm | 46 objets OSM |
| VIIRS, alertes, déploiement | À réaliser | scripts/ | Accès service et comptes à valider |
