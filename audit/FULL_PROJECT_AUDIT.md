# Audit technique, scientifique et fonctionnel de GhabaWatch

SUP’COM · État audité au 9 décembre 2026 (Afrique/Tunis). Les numéros sont les responsabilités du brief. Le rapport évalue les livrables observables, sans inférer l’effort individuel.

## 1. Synthèse exécutive

Le périmètre observé est estimé à **71,11 % implémenté**. **21 exigences sur 45 (46,67 %)** ont une vérification directe, onze sur données réelles et dix sur données synthétiques. Le score moyen des six modules est **50,81/100**, avec **90 %** de couverture des dimensions pondérées. Ces chiffres sont provisoires en l’absence de l’énoncé SUP’COM original. Deux P0 et huit P1 sont recensés. Une démonstration académique locale et partielle est réalisable. La démonstration des six modules et la mise en exploitation restent bloquées par les livrables d’intervention, la cohérence de l’emprise post-incendie et les raccordements de la carte commune. [Synthèse exécutive](AUDIT_EXECUTIVE_SUMMARY.md).

## 2. Objectifs du projet

GhabaWatch vise à coordonner la prévention, le signalement, la détection, la surveillance, l’intervention, l’évacuation et le bilan des feux dans les zones pilotes tunisiennes. L’architecture utilise ArcGIS Online pour les usages cartographiques, avec traitements locaux pour la météo, le risque structurel, le modèle IA et la télédétection.

## 3. Méthode et limites

Recherche de l’énoncé, pièces jointes, README, arbres et historique de toutes les références disponibles, scripts, notebooks, artefacts non versionnés et données locales. Aucun énoncé original n’a été identifié dans les fichiers donnés et les arbres Git. La matrice reprend donc les exigences **provisoires** du brief. Elle couvre séparément code, exécution, données, déploiement et limites attribuables à l’accès.

Les tests réutilisent les dépendances déjà présentes. Les notebooks ont été inspectés, puis M06 a été exécuté avec des données copiées et sorties temporaires. Les opérations institutionnelles demandent une session lecteur autorisée. Les vérifications publiques ArcGIS se sont limitées aux métadonnées. Aucune écriture ArcGIS, notification réelle, planification, fusion ou modification d’un fichier d’application n’a été effectuée. Le changement préalable du notebook 01 dans l’index a été conservé. [Tests](TEST_EXECUTION_REPORT.md) · [ArcGIS](ARCGIS_DEPLOYMENT_AUDIT.md).

## 4. État du dépôt

`HEAD=6b28871` sur `feature/post-incendie-alerte`. `main=e47b423` local a dix commits de retard sur `origin/main=55898a9`. GitHub a confirmé les six pointes et `HEAD → main`, puis la récupération sans fusion a abouti. Dans l’index se trouve une modification préexistante de `01_exploration_data.ipynb` (blob `3081b0b`). Les entrées FIRMS, Sentinel-2, OSM, SQLite et les exports disponibles appartiennent au répertoire non versionné. [Git](GIT_INTEGRATION_REPORT.md).

## 5. Intégration Git

M01 est fusionné par la PR #3 et le socle M06 par la PR #2. M02, M04, M05 et le delta récent de M06 sont sur des branches distinctes. M03 absent des références visibles. La simulation Git confirme un conflit de `.gitignore` avec M04. Les autres simulations individuelles ne montrent pas de marqueur de conflit. Aucun contournement de ce conflit ni fusion n’a été réalisé. [Matrice Git et SHAs](GIT_INTEGRATION_REPORT.md).

## 6. Architecture réelle

M01 assemble XLSForm, générateur et applications Esri déclarées. M02 forme un notebook de calcul et de publication. M04 dispose d’un package et d’une CLI, M05 de scripts Python et d’une page OpenLayers sur WFS. M06 associe deux traitements Python, trois notebooks, des fichiers géographiques et SQLite. Il n’y a pas de backend d’application, base métier, identifiant d’événement partagé ni chaîne de déploiement commune attestés. [Cinq diagrammes Mermaid](ARCHITECTURE_AUDIT.md).

## 7. Membre 1 — Signalement citoyen

Preuves sur `origin/main` et `735fe15`. `survey123/GW_signaler_feu.xlsx` contient les feuilles survey/choices/settings, position, type, gravité, menace, date/heure, photo, commentaire, téléphone et champs masqués de validation agent. L’inspection confirme la structure, pas sa conformité côté connecteur. `scripts/generer_signalements_test.py:82,127,177` a généré 25 signalements fictifs sur des sites prédéfinis. `sync_survey.ps1` prépare la synchronisation locale du projet Survey123 et demande une opération en dehors de la génération. Les README par application définissent la configuration, le rôle agent, la vue source, les filtres et le contenu StoryMap. La documentation utilise deux noms pour la couche de signalement. L’usage du formulaire dans l’iframe StoryMap est décrit comme contraint par le partage. Les métadonnées Dashboard et StoryMap ont renvoyé le code ArcGIS 403 en lecture anonyme. L’accès public du lien de soumission et le traitement d’un incident de bout en bout nécessitent un test depuis le rôle approprié. Implémentation **70 %**, note **57,35**, couverture des dimensions **85 %**. [ArcGIS](ARCGIS_DEPLOYMENT_AUDIT.md).

## 8. Membre 2 — Danger météo et portail

Preuves sur `origin/p2-danger-meteo@29ac29a`. `p2- meteo.ipynb` définit sept délégations, Open-Meteo forecast/archive, score pondéré, couches, symbologie et carte avec VIIRS. Les cellules 9 et 11 séparent l’acquisition et la formule. Sur bornes synthétiques, les scores 0 et 100 sont reproduits. Une requête réelle et indépendante de connectivité Open-Meteo archive pour le 10 août 2026 a répondu 35,0 °C au point de contrôle de Bargou. Les sept valeurs datées consignées dans le notebook de l’équipe n’ont pas été recalculées depuis leurs géométries. Un portage autonome doit rendre explicites fuseau, date, unités, valeurs manquantes et identifiants. Les cellules 13, 17 et 19 écrivent dans ArcGIS et peuvent vider les entités avant rechargement. Le portail photographié est **Instant Apps**. Le brief mentionne Experience Builder. Les trois items déclarés renvoient 403 en lecture anonyme. Aucun renouvellement quotidien automatique n’est prouvé. Implémentation **71,43 %**, note **53,75**. [Déploiement](ARCGIS_DEPLOYMENT_AUDIT.md) · [Sécurité](SECURITY_AUDIT.md).

## 9. Membre 3 — Intervention et évacuation

Aucun module, branche ni sortie attribuable dans les six arbres et l’historique Git. Le GeoJSON de routes M05 sert de facteur de proximité. Les paires de localités M06 sont calculées en ligne droite. Aucun des deux ne montre un graphe routable, une isochrone ou un trajet d’évacuation. Le résultat de **0 % d’implémentation observable** et la note **0** s’appliquent au périmètre inspecté avec une couverture de dimensions de 55 %. Aucun constat sur le travail hors dépôt. Fournir une référence source, une carte et la preuve d’un trajet avec départ, arrivée, coûts, restrictions et scénario de fermeture.

## 10. Membre 4 — Risque IA

Preuves sur `origin/hadil@8befc1f`, sous `modules/risque_ia`. Les commandes de `__main__.py` orquestrent grille, collecte, préparation, entraînement, test et export. Les tests reproduisent le chemin synthétique, y compris GeoJSON, score et dates. `docs/verification_reelle.json` contient des résultats auteur en validation 2025 et des vérifications d’exports datés du 28 et du 29 août 2026. L’audit n’a pas retrouvé les entrées réelles complètes pour rerun. Les 21 positifs sur 233 325 mailles-jours et 2 vrais positifs au seuil documenté limitent la pertinence opérationnelle. Le jeu 2026 est explicitement indisponible et aucune publication ArcGIS n’est revendiquée dans ce bilan. Le score RF demeure indicatif, avec un risque de dépendance par jour, maille et épisode malgré une séparation temporelle. Implémentation **83,33 %**, note **68,75**. [Validité ML et métriques](SCIENTIFIC_VALIDATION_REPORT.md).

## 11. Membre 5 — Risque structurel

Preuves sur `origin/feature/risque-structurel@16a4e24`. `01_telecharger_ndvi.py` sélectionne des produits Sentinel-2, applique SCL et produit NDVI médian. `02_telecharger_routes.py` récupère les routes OSM. `03_carte_risque.py` reprojecte le relief, calcule pente/exposition/distance aux routes, superpose quatre notes et écrit les couches agrégées et leur sensibilité. `04_publier_geoserver.py`, Compose et OpenLayers couvrent publication locale et essai WFS. Le noyau a rendu 64 géométries valides et trois GeoTIFF sur un jeu contrôlé. Un MNT réel et un manifeste de provenance n’ont pas été trouvés parmi les intrants disponibles. L’audit n’a pas pu valider les couches et WFS réels. L’image GeoServer épinglée fait l’objet d’avis de sécurité et le secours est configuré pour loopback. Implémentation **90 %**, note **51,25**. [Contrôles scientifiques](SCIENTIFIC_VALIDATION_REPORT.md) · [Sécurité](SECURITY_AUDIT.md).

## 12. Membre 6 — Post-incendie et alerte

Preuves sur `6b28871`, `2c44e97`, l’index isolé et les résultats locaux. Les sections A à F ont produit les constats suivants.

| Sous-pipeline | Preuve directe | Limite |
|---|---|---|
| FIRMS | Comptes 2 209 + 2 153, 143 et 118, et 107 points type 0 de Bargou sur 27–31 août. Confidence 86 nominales, 10 fortes, 11 faibles. | L’archive s’arrête le 31/08. Détection thermique et incident validé ont des significations distinctes. |
| Sentinel-2 | Deux produits L2A T32SNE, B8A/B12/SCL et XML calibrés, empreintes vérifiées. | Dépendances CDSE pour un nouvel événement. |
| dNBR et exports | 95 836 / 96 138 pixels valides. 3 833,44 ha classés, 2 090,12 ha de changement potentiel, 1 290,44 ha de sévérité indicative modérée forte ou forte, 3 562 polygones. Reproduction à l’identique des rasters et CSV de référence. | La zone est limitée. L’index du notebook 01 change l’AOI, puis 02 donne 2 440,48 ha au seuil avec les mêmes scènes. |
| Proximité | Cache 60 villages (51+9), 25 paires sur 107 détections historiques. 14 Aïn Boussaadia et 11 Dhamen El Karoub, seuil strict testé, absence de resimulation au deuxième passage. | Le repli du GeoJSON manuel donne 46 villages. Les points villageois et les centres VIIRS approchent les distances physiques. |
| VIIRS live | Requête régionale réelle le 9 décembre à 17:01 UTC. Source âgée de 6 min 19 s, résultat `ok_empty`. | Un contrôle ponctuel réel. Cas positifs live exercés par doublures. |
| Notifications | 03 synthétique, SMTP doublé, états persistants, retries et TLS contrôlés. Aucun envoi réel. | Comptes, destinataires autorisés, réception, réconciliation des tentatives et persistance en hébergé à prouver. |
| ArcGIS et automatisation | Paquet Severity et Villages vérifié localement. Script de publication, guide de tâches et configurations de rôles. | Trois IDs nuls, ni partage, hébergement, tâche ou publication automatique des Alerts attestés. |

Le code isolé a passé **41 tests**, trois opt-in réseau ignorés. Le M06 d’`origin/main` a passé 37 tests avec trois ignorés. L’exécution de 01 indexé, de 02 sur deux AOI et de 03 synthétique a réussi. Les sorties de 02 ne sont comparables que si l’empreinte d’AOI est conservée. Les ressources à attacher au déploiement comprennent manifeste d’entrées, paquet cartographique, état de service, groupe et identifiant de l’item, preuve de persistance et historique des tâches. Implémentation **82,35 %**, note **73,75**. [Validation détaillée](SCIENTIFIC_VALIDATION_REPORT.md) · [Scénarios](DEMONSTRATION_READINESS.md).

## 13. Validité scientifique et géospatiale

Les rectangles des pilotes correspondent dans M04, M05 et M06. M01 utilise des sites d’exemple et M02 des délégations de forme différente. EPSG:4326 sert à l’échange et UTM 32N sert aux distances, grilles et surfaces de M04–M06. Le constat le plus sérieux concerne l’AOI divergente. Les surfaces dNBR sont des estimations spectrales et les seuils de classe doivent être ajustés au contexte. M04 classe la propension relative à observer une détection VIIRS. Les artefacts bornent l’interprétation à un score expérimental. M02 mesure la météo quotidienne. M05 estime une susceptibilité structurelle de résolution et de temps différents. Les anomalies VIIRS et les incidents confirmés par agent nécessitent deux représentations distinctes. [Contrôles de CRS, géométrie, nodata, incertitude et évaluation ML](SCIENTIFIC_VALIDATION_REPORT.md).

## 14. Qualité logicielle

M06 a la meilleure séparation des responsabilités (prétraitement, stockage, mail, acquisition, sortie) et des tests spécifiques. Les réserves sont la duplication indexée de 01, l’état de sortie partiel et le backend graphique par défaut. M04 a des points d’entrée clairs, gardes temporelles et empreintes, avec warnings de dépréciation et absence d’entraînement réel autonome dans ce clone. M05 possède des scripts lisibles, mais chemins et sources d’entrées peu documentés, et la logique des axes WFS est ad hoc. M02 concentre authentification, traitements, installation et écritures dans le même notebook, ce qui empêche un Run All d’audit. M01 dispose d’un XLSForm et d’un générateur distincts, avec droits et migrations documentés en dehors d’un test de bout en bout. Les mécanismes de mise à jour incluent des opérations non atomiques. Aucun benchmark soutenu n’a été effectué. [Détail test](TEST_EXECUTION_REPORT.md).

## 15. Sécurité

Les principaux points sont l’image GeoServer ancienne, les politiques publiques M02, la collecte de contacts M01, le chargement joblib M04 et les droits/boîtes d’exploitation M06. Aucun `.env` actif versionné n’a été trouvé dans les 18 commits. La recherche de 101 blobs distingue risques de secret et motifs de test. Les contrôles d’intégrité de SAFE, TLS, paramètres d’envoi et garde-fous ArcGIS ont été examinés. La vérification OSV de 168 couples Python paquet/version relève trois avis pour `soupsieve==2.10` dans le verrou racine. Les dépendances natives et les autorisations institutionnelles restent à évaluer. [Audit sécurité et versions](SECURITY_AUDIT.md).

## 16. Tests et reproductibilité

Deux suites distinctes sur les branches de développement donnent 50 tests réussis et 3 ignorés. La version M06 d’`origin/main` ajoute une comparaison sur un sous-ensemble de 37 réussis et 3 ignorés. Le premier essai M06 sous Tk échoue sur le rendu. Agg résout le problème. La documentation racine cible Python 3.11, alors que l’audit s’appuie sur 3.13.5 et des dépendances disponibles. Le fichier racine fixe un environnement ArcGIS, M06 indique des contraintes de versions et M04 fournit un verrou séparé. M05 n’a ni verrou spécifique ni chaîne d’intrants complète. Aucun workflow CI n’a été identifié. Sans profils institutionnels, caches et manifeste de données, un clone neuf ne permet pas de reproduire l’ensemble. Il manque en particulier une procédure d’installation fraîche, reprise et restauration des sorties, journaux et supervision, stratégie de livraisons et matrice des versions validées. [Commandes et résultats](TEST_EXECUTION_REPORT.md).

## 17. Services externes

| Fournisseur et endpoint | Module / usage / formats | Accès, licence, fréquence | Tolérance à la panne et preuve |
|---|---|---|---|
| NASA FIRMS archives et `/data/country` | M04 et M06, VIIRS standard CSV, dates UTC et couverture | Téléchargements archive et catalogues annuels par produit. Citation NASA EOSDIS/LANCE. Disponibilité dépend de la période et du produit. | M04 GET timeout 90 s et cache annuel, import manuel documenté. Absence de 2026 dans le bilan. M06 copies CSV contrôlées. Traitement local reproductible. |
| Copernicus CDSE catalogue OData et Nodes | M06, inventaire JSON et SAFE XML/JP2 | Catalogue public, téléchargement avec jeton CDSE et quotas selon profil. Reprise selon revisites/passage nuageux. Attribution Copernicus. | Requêtes paginées, retries HTTP, téléchargement sélectif, tailles et SHA-256. Deux produits locaux valides. Sonde catalogue avant positive. Requête après sans réponse exploitable, produit local contrôlé. |
| Esri Living Atlas VIIRS FeatureServer/0 | M02 carte et M06 flux points/heures/FRP | Service public confirmé. Actualisation proche temps réel, dépendante du traitement satellite. Crédit et termes Esri, cache de métadonnées annoncé par service. | M06 filtre 24 h et rejette âge >6 h, lecture paginée et timeout 8/60 s. Un seul endpoint live. La lecture live M06 du 9 décembre est fraîche et vide. M02 déclare l’affichage de la couche. Découplage en mode historique. |
| Open-Meteo `api.open-meteo.com/v1/forecast` et `archive-api.open-meteo.com/v1/archive` | M02 délégations jour et archive, M04 ERA5 points/zone, JSON quotidien | Offre publique non commerciale, CC BY 4.0, plafonds publiés par heure/jour, disponibilité non garantie. Prévisions et archives avec temporalités différentes. | M02 GET 60 s, sans cache fournisseur local autonome observé. M04 timeout 90 s, reprises et cache par zone. Sonde archive 2026-08-10 réussie. |
| HDX/OCHA COD-AB | M02 limites admin3 comme Feature Layer ArcGIS | Révision de référence suivant catalogue et contributeurs. Licence de l’extrait utilisé à confirmer. | Le notebook recherche une couche existante. Pas de chargement de secours public automatique ni provenance de version intégrée démontrée. |
| OSM / Overpass `overpass-api.de/api/interpreter` et miroir `overpass.private.coffee` | M05 routes, M06 villages, JSON puis GeoJSON | ODbL et attribution. Service bénévole à limites dynamiques par instance, base évolutive. | M05 deux serveurs et tentatives. M06 cache 30 jours, export manuel ou item ArcGIS. Cache du 3/12 rejoué. Bon ordre des axes vérifié. |
| ESA WorldCover S3 `v200/2021/map` | M04 fraction arborée, COG 10 m | CC BY 4.0, millésime fixé à 2021. Accès public avec accès partiel. | GDAL timeout 90 s, 2 reprises et extraits locaux avec manifestes. Tuile réelle non relue dans cet audit. |
| Microsoft Planetary Computer STAC et SAS | M05 Sentinel-2 L2A, JSON STAC et COG | STAC public, jeton SAS temporaire pour lecture. Termes Copernicus et limitation du service. | Les scripts gèrent erreurs/reprises en JSON et lisent les bandes par fenêtres. Aucun relevé d’actifs authentifiés dans l’audit. |
| MNT en GeoTIFF local | M05, pente/exposition | Fournisseur, date, licence et résolution d’origine non identifiés sur la branche. | Absence de téléchargement documenté. Trou dans la mosaïque rejeté. Un MNT réel manquant empêche un rejeu complet. |
| ArcGIS Online SUP’COM et OGC WFS | M01, M02, M05, M06, REST/GeoJSON/JSON ArcGIS/GML | Compte institutionnel, droits de publication, partage et crédits par usage. Accès WFS selon item, CORS et jeton. | Dashboard/StoryMap M01 et trois items M02 → code ArcGIS 403 sans compte. GetCapabilities WFS distant sans réponse exploitable sur deux tentatives. Secours GeoServer à homologuer. |
| CDN jsDelivr et fond OSM | M05 OpenLayers 10.2.1 et fond carto | CDN et tuiles publiques soumis à leurs politiques. | Dépendances du client navigateur. Pas de paquet hors ligne livré. |
| Fournisseur SMTP paramétrable | M06 transport TLS/STARTTLS, e-mail / SQLite | Compte/destinataires autorisés, envoi par cycle, quotas du fournisseur à confirmer. | Timeout 25 s, max trois tentatives explicites et état pending pour erreur ambiguë. Tests doublés. Livraison réelle non attestée. |

Les dépendances sans repli opérationnel démontré sont ArcGIS pour les applications, Living Atlas pour une alerte live et Open-Meteo pour le calcul météo du jour. Le cache Overpass réduit le risque d’indisponibilité en M06, mais peut modifier la couverture en repli manuel. [FIRMS](https://firms.modaps.eosdis.nasa.gov/download/) · [Copernicus OData](https://documentation.dataspace.copernicus.eu/APIs/OData.html) · [Open-Meteo](https://open-meteo.com/en/terms) · [Overpass](https://wiki.openstreetmap.org/wiki/Overpass_API) · [WorldCover](https://esa-worldcover.org/en/data-access) · [Planetary Computer](https://planetarycomputer.microsoft.com/docs/).

## 18. Intégration ArcGIS

M01 déclare formulaire, couches, Field Maps, Dashboard et StoryMap. M02 documente un portail Instant Apps et sa carte. M04 ne déclare aucune publication. M05 propose WFS et client OpenLayers. M06 dispose de deux paquets prêts localement, d’un chemin de publication et d’une cible Alerts à connecter. La configuration des propriétaires, privilèges, crédits, symbologie et pop-ups doit être validée depuis l’organisation. Les réponses HTTP et les captures seules ne suffisent pas à établir l’usage des items depuis le compte du jury. [Inventaire des composants](ARCGIS_DEPLOYMENT_AUDIT.md).

## 19. Intégration intermodules

Dix liens intermodules ont été examinés et aucun n’a de consommation démontrée par un autre module. Le même flux Living Atlas est appelé directement par M02/M06. L’organisation par dossiers simplifie la séparation mais ne fixe pas le schéma spatial et temporel. Les six familles d’artefacts partagent souvent GeoJSON/ArcGIS, mais le danger météo porte sur des délégations, M04 sur 1 km, M05 sur 500 m, M06 sur pixels 20 m et points, M01 sur des signalements. Harmoniser projection pour l’échange, période de référence, clés et statut de confirmation sans agréger les scores sémantiquement différents. [Matrice d’interfaces](INTEGRATION_MATRIX.csv).

## 20. Évaluation et couverture

Chaque ligne de la [matrice d’exigences](REQUIREMENTS_COMPLIANCE_MATRIX.csv) vaut 1 si un traitement ou livrable substantiel existe, 0,5 pour une preuve partielle (configuration, script conditionnel incomplet, documentation de l’opération externe ou artefact ne couvrant qu’une partie), 0 si absent dans le périmètre. La moyenne sur les 45 lignes donne 71,11 %. La vérification directe exige une exécution ou une comparaison indépendante sur données réelles ou synthétiques. Les captures et chiffres d’auteur seuls soutiennent l’implémentation, pas cette fraction. Les tests techniques indépendants, métadonnées de service public et preuves d’accès institutionnel répondent à des questions différentes.

Dimensions notées de 0 à 4. 0 absence constatée, 1 fragment ou configuration, 2 mise en œuvre partielle ou preuves limitées, 3 traitement substantiel avec écarts identifiés, 4 dimension couverte sur le périmètre local pertinent. Pondérations dans l’ordre 30 % fonctionnel, 20 % scientifique, 15 % tests/reproductibilité, 10 % logiciel, 15 % ArcGIS/déploiement, 10 % documentation/démo. Le score est la moyenne pondérée divisée par 4 et multipliée par 100, réajustée sur les poids **évalués**. `NOT ASSESSED` retire le poids du dénominateur et baisse la couverture. La disponibilité générale reste qualitative. Le score global est la moyenne simple des six notes. Le niveau de confiance reflète la qualité des preuves. Un même module peut avoir un niveau différent local et déploiement.

| Membre | Fonctionnel / science / tests / qualité / déploiement / doc (sur 4) | Justification des dimensions |
|---|---|---|
| 1 | 3 / 2 / 1 / 2 / NA / 3 | XLSForm et parcours décrits. GPS sur sites fictifs. Générateur testé seul. Scripts lisibles mais dépendants de droits. Déploiement non évalué faute d’accès. Guide par application. |
| 2 | 3 / 2 / 1 / 1 / 2 / 3 | Indice et carte. Formule empirique et emprises variables. Fonctions isolées. Run All installe et écrit. Captures/IDs et refus anonyme. Procédures détaillées. |
| 3 | 0 / NA / NA / NA / 0 / 0 | Aucun livrable, documentation ou carte sous contrôle. Science, tests et qualité non évaluables. |
| 4 | 4 / 2 / 3 / 3 / 0 / 4 | Chaîne structurée avec sorties. Faible validation réelle et test final absent. Tests synthétiques et verrou. CLI et guards métier. Publication explicitement non faite. Bilan détaillé. |
| 5 | 3 / 2 / 2 / 2 / 1 / 1 | Acquisition, overlay et WFS. Pas de calibration externe. Noyau synthétique confirmé mais données absentes. Peu de configuration. WFS référencé. Consignes dans les scripts. |
| 6 | 3 / 3 / 4 / 3 / 1 / 4 | Deux chaînes complètes localement et intégration inachevée. DNBR reproduit avec limite et conflit d’AOI. Couverture de tests et notebooks. Séparation stockage/SMTP/données. Export local prêt. Guides et provenance. |

Les [scores individuels et la couverture](MODULE_COMPLETION_MATRIX.csv) distinguent complétion, vérification, science, déploiement, documentation, note et confiance. Pour M03, l’état extérieur aux références est inconnu et ne permet pas une évaluation du travail personnel.

## 21. Blocages critiques

- **P0-01.** Absence de livrable d’intervention/évacuation dans les refs confirmées, donc la chaîne complète est impossible à reproduire dans ce périmètre.
- **P0-02.** Divergence réelle d’AOI pendant le passage 01 indexé → 02, avec 350,36 ha d’écart pour dNBR ≥0,10. La référence publiée localement correspond à l’AOI du script.

Les huit P1 couvrent référence commune, accès, parcours M01, portail et calcul M02, discours IA, M05 et secours WFS, kit M06 et cahier officiel. [Plan d’action](PRIORITIZED_ACTION_PLAN.md).

## 22. Plan d’action

Figer le périmètre académique et la référence, rendre le résultat Bargou reproductible à partir des notebooks dans l’ordre, obtenir une preuve routée M03, rendre les couches consultables par le jury et répéter un scénario daté. Pour la production, poursuivre par homologation des données, des rôles, des mises à jour, du flux de notifications et de la supervision. [Responsables et critères de clôture](PRIORITIZED_ACTION_PLAN.md).

## 23. Démonstration

Prévoir une démonstration de scénarios indépendants si le projet intégré reste indisponible. Le support local peut associer signalements fictifs, indice météo expliqué, modèle et overlay étiquetés prototypes, cartes Bargou reproduites et alertes simulées. Compléter le minimum de démo avec une preuve de parcours M03, les couches sur une même carte et un compte lecteur. [Matrice de scénarios et replis](DEMONSTRATION_READINESS.md).

## 24. Conclusion

Le dépôt confirme des implémentations substantielles. Le projet entier, les six modules indépendants et leur intégration ne sont pas démontrés. Les résultats post-incendie sont techniquement crédibles sous une AOI fixée et avec des seuils indicatifs. La généralisation IA, le risque structurel, le danger météo et le routage exigent leurs preuves propres. La reproductibilité est partielle et dépend de l’environnement et des intrants. L’écosystème ArcGIS complet et les automatisations opérationnelles restent à vérifier. Une démonstration académique partielle est possible. Une démonstration intégrale et une utilisation réelle nécessitent la clôture des blocages et une validation de bout en bout.
