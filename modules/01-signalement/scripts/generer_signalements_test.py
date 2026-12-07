"""
GhabaWatch — Module 01 (Signalement citoyen)
Génère des signalements de feu de TEST dans la couche Survey123 « GW_signaler_feu ».

Les points sont placés autour de sites forestiers réels de la zone pilote
(Jendouba nord et Jebel Bargou / Siliana), avec des dates de l'été 2026,
pour que le tableau de bord ait des données à afficher pendant la démo.

Chaque signalement créé a un commentaire qui commence par « TEST - » :
on peut donc tous les retrouver et les supprimer facilement avant la vraie démo.

Utilisation (depuis la racine du dépôt, dans le terminal de VS Code) :

    .\\.venv\\Scripts\\python.exe modules\\01-signalement\\scripts\\generer_signalements_test.py --dry-run
    .\\.venv\\Scripts\\python.exe modules\\01-signalement\\scripts\\generer_signalements_test.py
    .\\.venv\\Scripts\\python.exe modules\\01-signalement\\scripts\\generer_signalements_test.py --supprimer

Options :
    --nombre N     nombre de signalements à créer (défaut : 25)
    --dry-run      affiche les signalements sans rien envoyer à ArcGIS Online
    --supprimer    supprime tous les signalements dont le commentaire commence par « TEST - »
    --graine N     graine aléatoire (même graine = mêmes signalements)
    --csv FICHIER  écrit les signalements dans un CSV, sans connexion, pour les ajouter
                   depuis ArcGIS Online (Données > Mettre à jour les données)

Le mot de passe est demandé dans le terminal et n'est jamais enregistré.
"""

import argparse
import getpass
import random
from datetime import datetime, timedelta, timezone

PORTAIL = "https://supcom.maps.arcgis.com"
UTILISATEUR = "supcom4"
ITEM_ID_COUCHE = "6fc82e8709104817b7348be9abf74fd0"  # couche d'entités GW_signaler_feu

# Sites forestiers de la zone pilote : (nom, latitude, longitude)
SITES = [
    ("Aïn Draham", 36.780, 8.690),
    ("Forêt de Melloula", 36.920, 8.640),
    ("Tabarka sud", 36.900, 8.760),
    ("Babouch", 36.800, 8.600),
    ("Beni Mtir", 36.740, 8.730),
    ("Hammam Bourguiba", 36.770, 8.570),
    ("Fernana", 36.660, 8.700),
    ("Jebel Bargou", 36.085, 9.605),
    ("Bargou ouest", 36.070, 9.540),
    ("Jebel Bargou nord", 36.130, 9.660),
]

TYPES = [("flammes_foret", 0.45), ("fumee", 0.30), ("flammes_cultures", 0.20), ("autre", 0.05)]
GRAVITES = [("faible", 0.35), ("moyen", 0.35), ("fort", 0.20), ("inconnu", 0.10)]
MENACES = [("non", 0.55), ("oui", 0.25), ("ne_sait_pas", 0.20)]
STATUTS = [("en_attente", 0.55), ("valide", 0.35), ("faux_signalement", 0.10)]

COMMENTAIRES = {
    "flammes_foret": "Flammes visibles dans la forêt",
    "fumee": "Colonne de fumée au-dessus des arbres",
    "flammes_cultures": "Feu dans des champs près de la forêt",
    "autre": "Odeur de brûlé, origine incertaine",
}
COMMENTAIRES_AGENT = {
    "valide": "Feu confirmé par la patrouille DGF",
    "faux_signalement": "Aucun feu constaté sur place",
}

DEBUT_SAISON = datetime(2026, 6, 1, tzinfo=timezone.utc)
FIN_SAISON = datetime(2026, 8, 31, tzinfo=timezone.utc)


def tirer(choix):
    """Tire une valeur selon des poids [(valeur, poids), ...]."""
    valeurs, poids = zip(*choix)
    return random.choices(valeurs, weights=poids, k=1)[0]


def en_millisecondes(d):
    return int(d.timestamp() * 1000)


def creer_signalement():
    nom_site, lat, lon = random.choice(SITES)
    # Petit décalage autour du site (environ ±2 km)
    lat += random.uniform(-0.018, 0.018)
    lon += random.uniform(-0.022, 0.022)

    # Date entre juin et fin août 2026, plutôt l'après-midi (pic des feux)
    jours = (FIN_SAISON - DEBUT_SAISON).days
    date_obs = DEBUT_SAISON + timedelta(days=random.randint(0, jours),
                                        hours=random.randint(10, 19),
                                        minutes=random.randint(0, 59))

    type_feu = tirer(TYPES)
    statut = tirer(STATUTS)

    attributs = {
        "type_feu": type_feu,
        "gravite": tirer(GRAVITES),
        "menace_habitations": tirer(MENACES),
        "date_observation": en_millisecondes(date_obs),
        "commentaire": f"TEST - {COMMENTAIRES[type_feu]} ({nom_site})",
        "source": "citoyen",
        "statut_validation": statut,
    }
    if statut in COMMENTAIRES_AGENT:
        attributs["commentaire_agent"] = COMMENTAIRES_AGENT[statut]
        attributs["date_validation"] = en_millisecondes(
            date_obs + timedelta(minutes=random.randint(20, 240)))

    return {
        "geometry": {"x": round(lon, 5), "y": round(lat, 5),
                     "spatialReference": {"wkid": 4326}},
        "attributes": attributs,
    }


def connexion(utilisateur=UTILISATEUR):
    from arcgis.gis import GIS
    mot_de_passe = getpass.getpass(f"Mot de passe ArcGIS Online pour {utilisateur} : ")
    gis = GIS(PORTAIL, utilisateur, mot_de_passe)
    print(f"Connectée en tant que {gis.users.me.username}")
    couche = gis.content.get(ITEM_ID_COUCHE).layers[0]
    return couche


def main():
    parser = argparse.ArgumentParser(description="Signalements de test GhabaWatch")
    parser.add_argument("--nombre", type=int, default=25)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--supprimer", action="store_true")
    parser.add_argument("--graine", type=int, default=2026)
    parser.add_argument("--utilisateur", default=UTILISATEUR,
                        help="nom d'utilisateur ArcGIS Online (respecter les majuscules)")
    parser.add_argument("--csv", metavar="FICHIER",
                        help="écrit les signalements dans un fichier CSV (sans connexion) "
                             "à ajouter ensuite à la couche depuis ArcGIS Online")
    args = parser.parse_args()

    if args.supprimer:
        couche = connexion(args.utilisateur)
        res = couche.query(where="commentaire LIKE 'TEST%'", return_ids_only=True)
        ids = res.get("objectIds") or []
        if not ids:
            print("Aucun signalement de test à supprimer.")
            return
        reponse = input(f"{len(ids)} signalements de test vont être supprimés. Continuer ? (oui/non) ")
        if reponse.strip().lower() != "oui":
            print("Annulé.")
            return
        resultat = couche.edit_features(deletes=",".join(str(i) for i in ids))
        ok = sum(1 for r in resultat.get("deleteResults", []) if r.get("success"))
        print(f"{ok} signalements supprimés sur {len(ids)}.")
        return

    random.seed(args.graine)
    signalements = [creer_signalement() for _ in range(args.nombre)]

    if args.csv:
        import csv
        champs = ["latitude", "longitude", "type_feu", "gravite", "menace_habitations",
                  "date_observation", "commentaire", "source", "statut_validation",
                  "commentaire_agent", "date_validation"]
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=champs)
            w.writeheader()
            for s in signalements:
                a = dict(s["attributes"])
                for cle in ("date_observation", "date_validation"):
                    if cle in a:
                        a[cle] = datetime.fromtimestamp(a[cle] / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                a["latitude"], a["longitude"] = s["geometry"]["y"], s["geometry"]["x"]
                w.writerow(a)
        print(f"{len(signalements)} signalements écrits dans {args.csv}")
        return

    if args.dry_run:
        for s in signalements:
            a, g = s["attributes"], s["geometry"]
            date = datetime.fromtimestamp(a["date_observation"] / 1000, tz=timezone.utc)
            print(f"{date:%d/%m %H:%M}  ({g['y']:.3f}, {g['x']:.3f})  "
                  f"{a['type_feu']:<17} {a['gravite']:<8} {a['statut_validation']:<17} {a['commentaire']}")
        print(f"\n{len(signalements)} signalements prêts (rien n'a été envoyé, mode --dry-run).")
        return

    couche = connexion(args.utilisateur)
    resultat = couche.edit_features(adds=signalements)
    ok = sum(1 for r in resultat.get("addResults", []) if r.get("success"))
    erreurs = [r.get("error") for r in resultat.get("addResults", []) if not r.get("success")]
    print(f"{ok} signalements de test créés sur {len(signalements)}.")
    if erreurs:
        print("Erreurs :", erreurs[:3])


if __name__ == "__main__":
    main()
