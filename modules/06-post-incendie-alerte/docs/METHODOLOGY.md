# Méthodologie

## Observations historiques et zone de recherche

La lecture FIRMS valide les colonnes, les coordonnées et les heures UTC puis déduplique les lignes exactes. Les rectangles pilotes configurés servent à la comparaison des zones. Pour `bargou_2026_08`, le code retient les détections de type 0 des 27–31 août, toutes confiances. Les points suivent l’ordre longitude, latitude en EPSG:4326. Leur enveloppe convexe est calculée en EPSG:32632, tamponnée de 1 000 m et intersectée avec le rectangle pilote projeté. Le polygone de recherche valide revient en EPSG:4326. Le tampon couvre les abords des détections sous une convention métrique et le rectangle évite d’étendre l’étude au-delà du pilote. La FRP et le centre moyen sont descriptifs.

`scripts.aoi.canonical_aoi` centralise le calcul. `bargou_event_metadata.json` et `burn_analysis_metadata.json` portent paramètres, CRS, dates, choix des points, géométrie, surface, boîte et empreintes CSV. Le SHA-256 d’un WKB 2D normalisé en ordre little-endian est stable face à un changement de départ des anneaux ou à l’inversion de leur sens. Le SHA-256 du fichier GeoJSON vérifie en plus sa sérialisation exacte. Le bilan vérifie ces valeurs avant le premier export. Toute révision utilise un dossier de travail distinct et est suivie des étapes de calcul et d’audit.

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

La couverture minimale commune est de 65 % des pixels dont le centre tombe dans l’AOI. Le rapport donne les fractions avant, après et commune. Les deux NBR, leur figure de comparaison, le dNBR et les superficies partagent le domaine valide commun. Le masque code 0 pour invalide dans la zone, 1 pour valide et 255 pour hors zone. Un pixel de 20 m × 20 m représente 0,04 ha, calculé à partir du déterminant absolu de la transformation affine.

Le polygone AOI mesure 3 848,22 ha par calcul géodésique WGS 84 et 3 845,47 ha par calcul plan en EPSG:32632. Une mesure dans Copernicus Browser porte sur le polygone affiché ou dessiné et peut différer selon la géométrie et la méthode de mesure. Le raster inclut les cellules dont le centre tombe dans l’AOI, soit 3 845,52 ha. La différence de 0,05 ha par rapport au polygone projeté vient de la discrétisation de ses bords. Le masque commun écarte 302 pixels, soit 12,08 ha, et laisse 3 833,44 ha classés. [Outils AOI et mesure de Copernicus Browser](https://documentation.dataspace.copernicus.eu/Applications/Browser.html)

| Code | Intervalle dNBR | Classe indicative |
|---|---|---|
| 1 | dNBR < −0,10 | Gain possible |
| 2 | −0,10 ≤ dNBR < 0,10 | Faible changement |
| 3 | 0,10 ≤ dNBR < 0,27 | Faible |
| 4 | 0,27 ≤ dNBR < 0,44 | Modérée faible |
| 5 | 0,44 ≤ dNBR < 0,66 | Modérée forte |
| 6 | 0,66 ≤ dNBR | Forte |

Les classes décrivent des changements spectraux. Les seuils proposés demandent une calibration de terrain en Tunisie. La classe SCL 5 peut inclure des secteurs brûlés ou un sol exposé. La classe 4 peut inclure des cultures. Examiner une composition optique (B04/B03/B02), la continuité spatiale de l’anomalie, le relief, les terres agricoles et des références indépendantes avant toute délimitation de surface brûlée. Les figures principales comparent les NBR. [Définition USGS du dNBR](https://burnseverity.cr.usgs.gov/glossary)

### Sensibilité du masque sur la paire réelle

Le SCL avant contient 6 542 pixels de classe 4 et 89 596 de classe 5 dans l’AOI. Après, il contient 5 192 pixels de classe 4, 90 644 de classe 5, 288 d’ombres portées (classe 2) et 14 non classés (classe 7). Ces 302 pixels expliquent exactement les exclusions. Aucun pixel SCL de nuage, d’ombre de nuage ou d’eau n’apparaît dans l’AOI à ces deux dates.

Le diagnostic `scripts.audit_burn` réintègre séparément le code 2 et le code 7 uniquement en mémoire. Les 288 pixels d’ombre recouvrés comprennent 275 pixels avec dNBR ≥ 0,10 (11,00 ha). Les 14 pixels non classés franchissent tous ce seuil (0,56 ha). Les valeurs des pixels déjà retenus restent identiques. Certains pixels écartés peuvent donc correspondre à des changements liés au feu. L’ombre et la classification incertaine limitent cette interprétation. La politique SCL [4, 5] et les seuils du livrable sont conservés. [Spécification SCL, tableau 68](https://sentiwiki.copernicus.eu/__attachments/1692737/S2-PDGS-CS-DI-PSD%20-%20S2%20Product%20Specification%20Document%202024%20-%2015.0.pdf?inst-v=0f5b269b-1e8e-45fa-879c-4de81a2a8e80#page=291)

Le minimum de dNBR est −0,089180. Les 6 690 pixels négatifs restent dans la classe de faible changement, car le seuil du gain possible est strictement inférieur à −0,10. Le diagnostic SCL n’ajoute aucun pixel sous ce seuil.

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

Le module surveille les villages et hameaux dont le point représentatif est à l’intérieur du rectangle pilote, limite comprise. Il recherche les points chauds dans les enveloppes tampons de 2 km. Pour les polygones OSM, il calcule un point représentatif intérieur. Les relations utilisent les anneaux assemblés à partir des membres Overpass. Les doublons par identifiant OSM, Wikidata ou nom et position arrondie fusionnent, en privilégiant les nœuds. Le rejeu historique charge le jeu figé de 60 points OSM normalisés. Les villages sans nom reçoivent leur référence OSM comme libellé. L’alimentation OSM peut être incomplète.

Le flux Live utilise les champs réels `acq_date`, `acq_time`, `hours_old`, `confidence`, `satellite` et `frp`. Le filtre par ancienneté côté serveur est complété par un contrôle UTC côté client. Le code vérifie l’heure de dernière mise à jour du service et collecte les identifiants par enveloppe avant de récupérer les géométries par lots. Le cache du dernier succès sert à l’audit. Une panne ou un flux périmé interrompt le cycle. Un service frais peut renvoyer zéro détection. La distance est celle du centre du pixel VIIRS au point représentatif du village et couvre toutes les paires. Les confiances faibles restent incluses par défaut.
