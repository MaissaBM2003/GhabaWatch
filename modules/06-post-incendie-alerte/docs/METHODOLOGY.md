# Méthodologie

## Observations historiques et zone de recherche

La lecture FIRMS exige des colonnes et des coordonnées valides, valide UTC, puis déduplique les lignes exactes. Les rectangles officiels servent à la comparaison des zones. Pour Bargou, le type 0 désigne un feu de végétation présumé. La FRP décrit la puissance radiative observée en MW. Le centre moyen est une statistique descriptive. L’AOI est l’enveloppe convexe projetée, tamponnée de 1 000 m puis intersectée avec Bargou. Elle sert à rechercher et découper les images. Les archives se terminent le 31 août.

## Bilan spectral

```mermaid
flowchart TD
    A[AOI et dates FIRMS] --> B[Recherche CDSE L2A]
    B --> C[B8A, B12, SCL et métadonnées]
    C --> D[Calibration puis masque SCL]
    D --> E[Grille commune UTM 32N à 20 m]
    E --> F[NBR avant et après]
    F --> G{Couverture commune suffisante}
    G -->|Oui| H[dNBR, classes et statistiques]
    G -->|Non| I[Rapport de rejet et nouvelle paire]
    H --> J[GeoTIFF, GeoJSON et figures]
```

Le NBR est `(B8A − B12) / (B8A + B12)` et le dNBR soustrait le NBR après du NBR avant. Les DN bruts utilisent `(DN + BOA_ADD_OFFSET) / BOA_QUANTIFICATION_VALUE`. Les zéros bruts, valeurs nodata et sommes proches de zéro ou négatives sont exclus. L’alignement emploie l’interpolation bilinéaire des réflectances valides et le voisin le plus proche pour les masques. Les classes SCL 4 (végétation) et 5 (non végétalisé) sont conservées. L’eau, les pixels non classés, ombres, nuages, cirrus, neige et pixels défectueux sont masqués. Le masquage en amont de la reprojection limite la contamination radiométrique des voisins.

L’éligibilité des scènes après l’incendie commence le 3 septembre dans la configuration. La recherche garde la fenêtre initiale du 1er au 15 septembre pour retracer la sélection. Le seuil de date suit le confinement rapporté le 2 septembre et laisse une marge d’un jour. Les opérations de refroidissement se poursuivaient et l’effet de la fumée reste à vérifier sur la paire. [Mosaïque FM](https://www.mosaiquefm.net/mobile/fr/actualite-regional-tunisie/1528989/siliana-l-incendie-du-mont-bargou-sous-controle)

La couverture minimale commune est de 65 % des pixels dont le centre tombe dans l’AOI. Le rapport donne les fractions avant, après et commune. Les deux NBR exportés, le dNBR et les superficies partagent le domaine valide commun, tandis que la figure de comparaison montre la couverture de chaque date. Le masque de validité code 0 pour invalide dans la zone, 1 pour valide et 255 pour hors zone. L’aire d’un pixel correspond au déterminant absolu de la transformation affine, exprimé en hectares après division par 10 000.

| Code | Intervalle dNBR | Classe indicative |
|---|---|---|
| 1 | dNBR < −0,10 | Gain possible |
| 2 | −0,10 ≤ dNBR < 0,10 | Faible changement |
| 3 | 0,10 ≤ dNBR < 0,27 | Faible |
| 4 | 0,27 ≤ dNBR < 0,44 | Modérée faible |
| 5 | 0,44 ≤ dNBR < 0,66 | Modérée forte |
| 6 | 0,66 ≤ dNBR | Forte |

Les classes décrivent des changements spectraux. Les seuils proposés demandent une calibration de terrain en Tunisie. La classe SCL 5 peut inclure des secteurs brûlés ou un sol exposé. La classe 4 peut inclure des cultures. Examiner une composition optique (B04/B03/B02), la continuité spatiale de l’anomalie, le relief, les terres agricoles et des références indépendantes avant toute délimitation de surface brûlée. Les figures principales comparent les NBR. [Définition USGS du dNBR](https://burnseverity.cr.usgs.gov/glossary)

## Localités et proximité

```mermaid
flowchart LR
    A[Flux Living Atlas ou archives FIRMS] --> B[Santé, dates et normalisation]
    O[Points représentatifs OSM] --> P[Index spatial UTM 32N]
    B --> P
    P --> Q[Chaque paire strictement à moins de 2 km]
    Q --> R[Clé stable et historique]
    R --> S[Simulation ou SMTP autorisé]
    R --> T[GeoJSON et journal]
```

Le module surveille les villages et hameaux dont le point représentatif est à l’intérieur, limite comprise, d’un rectangle officiel. Il recherche les points chauds dans les enveloppes tampons de 2 km, y compris au-delà de la frontière des rectangles. Pour les polygones OSM, le traitement calcule un point représentatif intérieur. Les relations utilisent les anneaux assemblés à partir des membres Overpass. Les doublons par identifiant OSM, Wikidata ou nom et position arrondie fusionnent, en privilégiant les nœuds. Les villages sans nom reçoivent leur référence OSM comme libellé. L’alimentation OSM peut être incomplète.

Le flux Live utilise les champs réels `acq_date`, `acq_time`, `hours_old`, `confidence`, `satellite` et `frp`. Le filtre par ancienneté côté serveur est complété par un contrôle UTC côté client. Le code vérifie l’heure de dernière mise à jour du service et collecte les identifiants par enveloppe avant de récupérer les géométries par lots. Le cache du dernier succès sert à l’audit. Une panne ou un flux périmé interrompt le cycle. Un service frais peut renvoyer zéro détection. La distance est celle du centre du pixel VIIRS au point représentatif du village et couvre toutes les paires. Les confiances faibles restent incluses par défaut.
