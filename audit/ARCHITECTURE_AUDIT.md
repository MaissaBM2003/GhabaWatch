# Architecture observée

ArcGIS Online sert de plateforme d’applications déclarées pour M01 et M02. Les traitements se répartissent entre Python, notebooks, couches ArcGIS et fichiers locaux. M04 produit des exports locaux et M05 a une page HTML/JavaScript OpenLayers et un GeoServer conteneurisé de secours. Les références examinées ne montrent aucun serveur applicatif propre à GhabaWatch, API métier commune, base centrale ou CI. SQLite M06 conserve les états de notification. Le stockage de GeoServer, s’il est lancé, est un volume Docker local. ArcGIS Online héberge les ressources documentées par les modules concernés.

## 1. Architecture globale observée

```mermaid
flowchart LR
  FORM["M01 XLSForm + script fictif"] -. "déploiement déclaré" .-> GIS["ArcGIS Online institutionnel"]
  M2["M02 notebook météo"] -. "couche + carte déclarées" .-> GIS
  M4["M04 package Python"] --> LOCAL["GeoJSON / PNG / CSV / GeoTIFF"]
  M5["M05 scripts + OpenLayers"] --> LOCAL
  M5 -. "WFS et secours configurés" .-> WFS["ArcGIS WFS / GeoServer"]
  M6["M06 notebooks + scripts"] --> LOCAL
  M6 --> DB["SQLite par mode"]
  M6 -. "publication conditionnelle" .-> GIS
  M3["M03 aucun livrable visible"]
```

## 2. Flux de données effectivement observés ou déclarés

```mermaid
flowchart TB
  C["M01 XLSForm"] -. "déclaré" .-> F["Couche de signalements"]
  F -. "déclaré" .-> D["Field Maps / Dashboard / StoryMap"]
  MO["Open-Meteo + délégations"] --> IND["M02 indice 0–100"]
  IND -. "déclaré" .-> PORT["Instant Apps"]
  VI["Living Atlas VIIRS"] -. "client M02" .-> PORT
  VI --> L["Client M06 via REST"]
  W["WorldCover + FIRMS + ERA5"] --> A["M04 score maille-jour"]
  M["Sentinel-2 + MNT + routes"] --> R["M05 grille 500 m"]
  AR["Archives FIRMS"] --> AOI["AOI M06"]
  AOI --> B["M06 dNBR + sévérité"]
  L --> P["M06 proximités"]
  OSM["Villages OSM"] --> P
  AR --> P
  P --> H["SQLite + GeoJSON par mode"]
```

## 3. Dépendances externes

```mermaid
flowchart LR
  A1["M01"] --> AG["Survey123 / Field Maps / Dashboards / StoryMaps"]
  A2["M02"] --> OM["Open-Meteo"]
  A2 --> HD["HDX via couche ArcGIS"]
  A2 --> LA["Living Atlas"]
  A4["M04"] --> OM
  A4 --> FIRMS["NASA FIRMS"]
  A4 --> WC["ESA WorldCover"]
  A5["M05"] --> PC["Planetary Computer"]
  A5 --> OSM["Overpass / OSM"]
  A5 --> WEB["WFS / CDN OpenLayers / fond OSM"]
  A6["M06"] --> FIRMS
  A6 --> OSM
  A6 --> LA
  A6 --> CD["Copernicus CDSE"]
  A6 -. "autorisation d’envoi requise" .-> SMTP["SMTP authentifié TLS"]
```

## 4. Déploiement observé

```mermaid
flowchart TB
  DEV["Poste de travail Windows / Python"] --> ART["Entrées privées au clone + sorties locales"]
  DEV --> DB["SQLite local"]
  COLAB["Kaggle / Colab documentés M02"] -. "connexion institutionnelle" .-> AG["ArcGIS Online SUP’COM"]
  BROWSER["Navigateur"] -. "accès d'audience à confirmer" .-> AG
  BROWSER --> OPEN["OpenLayers HTML M05"]
  OPEN -. "WFS distant configuré" .-> AG
  OPEN -. "repli local configuré" .-> GS["GeoServer Docker 127.0.0.1:8085"]
  DEV -. "préparation locale M06" .-> PACK["Severity et Villages GeoJSON"]
  PACK -. "publication à prouver" .-> AG
  NB["Notebook hébergé et tâches M06 à prouver"] -. "décrit dans le guide" .-> AG
```

## 5. Intégration proposée pour la démonstration

```mermaid
flowchart LR
  C["M01 signalement validé"] -.-> E["Contrat incident / zone / date proposé"]
  V["VIIRS type anomalie thermique"] -.-> E
  W["M02 danger météo"] -.-> MAP["Carte commune à assembler"]
  A["M04 score relatif"] -.-> MAP
  S["M05 susceptibilité structurelle"] -.-> MAP
  E -.-> I["M03 trajet / accessibilité à fournir"]
  I -.-> MAP
  B["M06 dNBR AOI figée"] -.-> MAP
  N["M06 proximité historique / simulation"] -.-> MAP
  MAP -.-> J["Portail et compte lecteur à valider"]
```

Les traits pointillés de ce dernier schéma désignent des raccordements proposés. Conserver les identités propres des observations et un identifiant d’événement de coordination. Ajouter `source`, `mode`, `observed_at_utc`, `valid_date`, `zone_id`, CRS, licence et horodatage de dernière actualisation. La [matrice des interfaces](INTEGRATION_MATRIX.csv) documente dix liens intermodules, un lien interne et la source VIIRS commune. Aucun des dix liens ne couvre un échange intermodule attesté dans l’audit.
