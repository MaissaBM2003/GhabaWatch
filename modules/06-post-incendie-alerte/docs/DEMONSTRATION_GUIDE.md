# Guide de démonstration

Lancer les commandes depuis le dossier du module, avec `$py` défini selon le README. Les scénarios A et F nécessitent les accès externes décrits dans les guides.

| Scénario | Démonstration |
|---|---|
| A · Bargou réel | Lancer `scripts.explore_firms` puis `scripts.download_sentinel2`. Vérifier les 107 détections et l’AOI. Télécharger les actifs de la paire retenue, lancer `scripts.run_burn_pipeline`, puis comparer les NBR, la part valide et la carte de classes dans le notebook 02. Consigner les observations visuelles après accès aux scènes. |
| B · Relecture FIRMS et OSM | Lancer `& $py -m scripts.run_alert_pipeline --mode HISTORICAL_REPLAY`. Ouvrir le GeoJSON et le résumé de `outputs/alerts/historical_replay/`. Les lignes portent le mode historique, la source et la distance. |
| C · Alerte synthétique à 1 500 m | Lancer `& $py -m scripts.run_alert_pipeline --mode SYNTHETIC_TEST --synthetic-distance 1500`. Montrer l’étiquette « Village fictif » et une paire. |
| D · Hors seuil | Relancer la même commande avec `--synthetic-distance 2001`, puis `2000`. Vérifier zéro paire dans les deux cas. |
| E · Déduplication | Rejouer la commande C deux fois avec le même répertoire de données. Comparer `simulated` et `duplicates`, puis vérifier l’entrée SQLite. Prendre un dossier `GW_DATA_DIR` de démonstration vide pour observer un premier passage avec une nouvelle base. |
| F · Tests autorisés | Faire un aperçu de couche, vérifier l’accès au groupe, puis appliquer le déploiement autorisé. Tester le fournisseur SMTP vers le seul destinataire de test convenu. Vérifier la soumission chez le prestataire et la réception. |

Pour un export de secours OSM, lancer `& $py -m scripts.download_villages --query`, copier la requête dans Overpass Turbo, l’exécuter, exporter en GeoJSON et placer le fichier dans `raw/osm/villages.geojson` ou utiliser `--local`. [Overpass Turbo](https://overpass-turbo.eu/) · [Attribution OSM](https://www.openstreetmap.org/copyright)

Pour un test SMTP dédié après accord, configurer le destinataire de test dans `.env`, puis envoyer un message d’intégration identifiable depuis PowerShell. Cette commande envoie un seul message réel.

```powershell
& $py -c "from email.message import EmailMessage; from scripts.config import load_settings; from scripts.send_alert import SMTPSettings, submit; load_settings(); s = SMTPSettings.from_env(); m = EmailMessage(); m['From'] = s.user; m['To'] = s.recipient; m['Subject'] = 'GhabaWatch - test SMTP autorise'; m.set_content('Message de test technique.'); submit(m, s)"
```

Pour une alerte réelle déclenchée par un point chaud récent, une fois le test validé, définir explicitement `DRY_RUN=false` et lancer `& $py -m scripts.run_alert_pipeline --mode LIVE_SEND --approve-email`. Les envois sont conditionnés à une paire observée dans la fenêtre du flux.

## Présentation en six diapositives

1. **Objectif et zones pilotes** — contexte SUP’COM, Bargou et Jendouba nord, indépendance du module.
2. **Archives VIIRS NASA FIRMS** — effectifs, confiance, FRP, secteur de recherche et dates observées.
3. **Méthode Sentinel-2** — paire candidate, calibration, masque, grille et équations NBR/dNBR.
4. **Résultat du bilan** — couverture et cartes si une paire réelle a été traitée. À défaut, montrer le manifeste et les résultats des tests de calcul clairement étiquetés.
5. **Alerte automatique** — sources, paires multiples, seuil strict, démonstration historique et déduplication.
6. **Intégration et limites** — géoservices attendus, groupe GhabaWatch, preuve de tests et étapes d’accès restant à valider.
