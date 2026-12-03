# GhabaWatch — Danger météo quotidien et portail citoyen

Module de **GhabaWatch**, une plateforme de prévention des feux de forêt dans le Nord-Ouest tunisien, réalisée sur ArcGIS Online (projet du cours *Technologies web pour IDS*, SUP'COM, 2026).

Ce module calcule un **indice de danger météo de 0 à 100** pour chaque délégation de la zone pilote, publie le résultat dans ArcGIS Online et l'affiche dans un portail web.

## Aperçu

**Portail citoyen** (ArcGIS Instant Apps) : danger météo du jour par délégation et feux actifs VIIRS.

![Portail GhabaWatch – Danger feu de forêt](portail.png)

**Carte web dans Map Viewer, 10 août 2026** : les 7 délégations colorées selon le niveau de danger, avec les feux actifs VIIRS. Un clic sur une délégation affiche l'indice, la température, l'humidité, le vent et les jours sans pluie.

![Carte du danger météo par délégation, 10 août 2026](carte.png)

## Zone pilote

| Zone | Délégations |
|---|---|
| Jendouba nord | Aïn Draham, Tabarka, Fernana, Amdoun, Bousalem, Balta Bou Aouane |
| Jebel Bargou (Siliana) | Bargou |

## Méthode

Pour chaque délégation, le Notebook récupère la météo du jour et des 7 jours précédents (API Open-Meteo), puis combine quatre facteurs :

| Facteur | Mesure | Score 0 → 1 | Poids |
|---|---|---|---|
| Chaleur | Température maximale | 20 °C → 40 °C | 30 % |
| Air sec | Humidité minimale | 60 % → 10 % | 30 % |
| Vent | Vent maximal | 0 → 50 km/h | 20 % |
| Sécheresse | Jours consécutifs sans pluie | 0 → 7 jours | 20 % |

L'indice est classé en 5 niveaux : faible (< 20), modéré (20–40), élevé (40–60), très élevé (60–80), extrême (≥ 80). C'est un indice simplifié, inspiré des indices de danger feu (Angström, FWI).

## Exemple : 10 août 2026

| Délégation | Indice | Niveau |
|---|---|---|
| Bousalem | 85,2 | Extrême |
| Balta Bou Aouane | 80,8 | Extrême |
| Amdoun | 77,9 | Très élevé |
| Fernana | 76,6 | Très élevé |
| Bargou | 65,3 | Très élevé |
| Aïn Draham | 61,5 | Très élevé |
| Tabarka | 57,3 | Élevé |

## Ce que fait le Notebook

1. Lit les délégations (limites administratives HDX / OCHA, niveau admin3) et garde celles de la zone pilote.
2. Interroge Open-Meteo : prévisions du jour, ou archive pour rejouer une date passée.
3. Calcule l'indice et le niveau de danger.
4. Crée ou met à jour la couche hébergée `GW_DangerMeteo_<nom>` dans ArcGIS Online.
5. Applique les couleurs des 5 niveaux.
6. Crée la carte web du portail : danger météo et feux actifs VIIRS (Living Atlas).

Le portail est une application ArcGIS Instant Apps (modèle Barre latérale) construite sur cette carte.

## Utilisation

1. Ouvrir `p2- meteo.ipynb` dans Kaggle (Internet activé) ou Google Colab.
2. Dans la cellule « Paramètres », régler `NOM`, `UTILISATEUR` et `DATE_SIMULATION` (`None` pour aujourd'hui, ou une date `"AAAA-MM-JJ"`).
3. Exécuter toutes les cellules. Le mot de passe ArcGIS est demandé au lancement, il n'est jamais enregistré.

Prérequis : un compte ArcGIS Online avec une couche des délégations nommée `GW_Delegations_<nom>`.

## Voir et tester (pour l'équipe)

**1. Voir le résultat, sans rien installer**
- Le Notebook s'affiche directement sur GitHub, avec ses tableaux de résultats : ouvrir `p2- meteo.ipynb`.
- Portail (connexion avec un compte SUP'COM) : https://supcom.maps.arcgis.com/apps/instant/sidebar/index.html?appid=17f1190174c04bedb033c6d39bcf52cb
- Carte web : https://supcom.maps.arcgis.com/home/item.html?id=d20eade7e9024577b981e553743362de
- Couche : https://supcom.maps.arcgis.com/home/item.html?id=6e86fe6dfea849bd9a4387b4467677ab

**2. Relancer le calcul soi-même (Kaggle, environ 5 min)**
1. Kaggle → Create → New Notebook → File → Import Notebook → `p2- meteo.ipynb`.
2. Session options → Internet → On (compte Kaggle vérifié par téléphone).
3. Dans la cellule « Paramètres », changer seulement :
   - `UTILISATEUR = "ton_compte_supcom"` ;
   - `NOM = "ton_prenom"` : ta couche s'appellera `GW_DangerMeteo_ton_prenom`, celle de Sirine n'est pas touchée ;
   - `COUCHE_DELEGATIONS = "GW_Delegations_sirine"` : réutilise la couche des délégations déjà importée ;
   - `DATE_SIMULATION` : `None` pour aujourd'hui, ou une date d'été comme `"2026-07-25"`.
4. Run All, puis taper son propre mot de passe ArcGIS.

## Technologies

Python · ArcGIS API for Python · ArcGIS Online (couches hébergées, Map Viewer, Instant Apps) · API Open-Meteo · Living Atlas (VIIRS) · données HDX / OCHA

## Sources des données

- Limites administratives : HDX / OCHA, *Tunisia – Subnational Administrative Boundaries* (COD-AB)
- Météo : Open-Meteo (prévisions et archive historique)
- Feux actifs : Esri Living Atlas, *Satellite (VIIRS) Thermal Hotspots and Fire Activity*
