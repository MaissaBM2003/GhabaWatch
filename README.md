# GhabaWatch — Module « Signalement citoyen et sensibilisation »

**GhabaWatch** est une plateforme ArcGIS Online de prévention et de gestion des feux de forêt dans le Nord-Ouest tunisien, développée par une équipe de 6 étudiant·e·s de 3e année à SUP'COM.

## Zone pilote

| Secteur | Longitude (E) | Latitude (N) |
|---|---|---|
| Jendouba nord | 8.55 → 9.05 | 36.55 → 37.00 |
| Jebel Bargou (Siliana) | 9.45 → 9.75 | 35.95 → 36.20 |

Système de coordonnées : **WGS 84 (EPSG:4326)**.

## Ce module

Le module **« Signalement citoyen et sensibilisation »** se trouve dans `modules/01-signalement/`. Il est indépendant des autres modules de l'équipe :

1. **Formulaire Survey123 « Signaler un feu »** (XLSForm) : photo, position GPS, type de feu, gravité, date/heure, commentaire, et champ de validation par un agent forestier.
2. **Carte Field Maps** pour les agents forestiers sur le terrain.
3. **Tableau de bord ArcGIS Dashboards** de suivi des signalements.
4. **Contenu de la StoryMap** de sensibilisation du public.
5. **Script Python** qui génère des signalements de test réalistes dans la zone pilote.

## Structure des dossiers

```
GhabaWatch/
├── modules/
│   └── 01-signalement/   # Module « Signalement citoyen et sensibilisation »
│       ├── survey123/    # Formulaire XLSForm « Signaler un feu »
│       ├── fieldmaps/    # Configuration et documentation de la carte Field Maps
│       ├── dashboard/    # Conception du tableau de bord ArcGIS Dashboards
│       ├── storymap/     # Textes et médias de la StoryMap de sensibilisation
│       └── scripts/      # Scripts Python (génération de signalements de test, etc.)
├── data/                 # Données locales — non versionné (voir .gitignore)
├── .gitattributes
├── .gitignore
├── requirements.txt
└── README.md
```

Chaque module de l'équipe a son propre dossier sous `modules/`. L'environnement Python (`requirements.txt`, `.venv`) est commun et reste à la racine.

## Installation de l'environnement

Prérequis : **Python 3.11** (3.10 à 3.12 acceptés) et **Git**.

```powershell
# 1. Cloner le dépôt puis se placer dans le dossier
git clone https://github.com/MaissaBM2003/GhabaWatch.git
cd GhabaWatch

# 2. Créer et activer l'environnement virtuel
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Installer les dépendances
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Activer nbstripout (nettoie les sorties des notebooks avant chaque commit)
nbstripout --install
```

> Si PowerShell refuse d'activer l'environnement, exécuter une fois :
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## Connexion à ArcGIS Online

Aucun mot de passe n'est stocké dans ce dépôt. La connexion se fait de manière **interactive** depuis Python (`arcgis.gis.GIS`), et les éventuels paramètres locaux vont dans un fichier `.env` exclu de Git.

## Branches

- `main` : version stable
- `feature/signalement-citoyen` : développement de ce module
