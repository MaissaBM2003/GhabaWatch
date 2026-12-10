# Intégration Git

État observé le 9 décembre 2026. La première connexion GitHub a échoué dans le shell restreint. `git ls-remote --symref origin HEAD 'refs/heads/*'` avec accès réseau autorisé a confirmé six branches et `HEAD → main`, toutes aux mêmes SHA que les références locales. `git -c gc.auto=0 fetch --no-tags --no-write-fetch-head origin` a ensuite réussi sans changement de pointe. Aucune branche distante supplémentaire n’a été annoncée. [Dépôt GitHub](https://github.com/MaissaBM2003/GhabaWatch).

| Référence | Pointe | Base avec origin/main | Retard / avance | Contenu et état |
|---|---|---|---|---|
| `main` local | `e47b423` | `e47b423` | 10 / 0 | Arborescence M01 essentiellement vide. Dix commits la séparent de la référence distante connue. |
| `origin/main` et `origin/HEAD` | `55898a9` | — | 0 / 0 | PR #3 M01 et PR #2 M06. Pas de M02, M03, M04 ni M05 dans cet arbre. |
| `origin/feature/signalement-citoyen` | `735fe15` | `735fe15` | 4 / 0 | M01 fusionné. XLSForm, scripts, documents Field Maps, Dashboard et StoryMap. |
| `origin/p2-danger-meteo` | `29ac29a` | `e47b423` | 10 / 3 | Notebook, README et deux captures M02. Aucune fusion visible. |
| `origin/hadil` | `8befc1f` | `2c44e97` | 7 / 1 | Package, notebook, tests, verrou et bilan M04. Ancienne version de M06 héritée de la base. |
| `origin/feature/risque-structurel` | `16a4e24` | `e47b423` | 10 / 1 | Scripts, page OpenLayers et Compose M05. Aucune fusion visible. |
| `feature/post-incendie-alerte` et `origin/feature/post-incendie-alerte` | `6b28871` | `8fcb09e` | 8 / 1 | PR #2 a intégré la base M06. Le delta local ajoute audit dNBR, figures, paquet ArcGIS et quatre tests. |
| Module d’intervention/évacuation | — | — | — | Aucune branche ni livrable identifiable dans les arbres et l’historique inspectés. |

`HEAD` pointe sur `6b28871d3bbe0e19f0dee62e85eda11164daa93f`. L’index contient déjà la modification du notebook `modules/06-post-incendie-alerte/notebooks/01_exploration_data.ipynb` (blob `3081b0b`, 257 insertions et 60 suppressions). Le diff de l’arbre contre l’index est vide au départ. Le notebook indexé diverge du commit et remplace l’AOI tamponnée par un rectangle sous le même nom de fichier. Le commit et `origin/main` appellent `scripts.explore_firms`. Les deux versions ont donc des résultats scientifiques distincts. Voir [validation](SCIENTIFIC_VALIDATION_REPORT.md).

## Simulation de fusion

`git merge-tree <base> origin/main <ref>` a été exécuté dans sa forme historique à trois arbres, sans effectuer de fusion ni d’écriture de référence. Le conflit textuel explicite est `.gitignore` avec `origin/hadil`. Les vérifications individuelles de M02, M05 et du delta M06 contre `origin/main` n’ont montré aucun marqueur de conflit. Cela ne vérifie pas la compatibilité des dépendances, des schémas ou d’une combinaison de toutes les branches.

La météo et M06 pointent vers le même service VIIRS mais l’intègrent par des clients séparés. M05 crée un GeoJSON de routes pour la distance euclidienne, sans preuve d’une seconde implémentation du routage M03. M06 présente une duplication effective du traitement FIRMS/AOI dans la version indexée de 01. Le README racine, centré sur M01, ne désigne ni un contrat commun des pilotes, ni un registre des couches, ni un mode de déploiement des six modules.

## Contributions observables

| Membre | Contributions attribuables dans Git |
|---|---|
| M01 | `02ce783`, `2ddbfa0`, `e342347`, `b7515e9`, `735fe15` pour XLSForm, synchronisation, génération de données, documentation et hygiène Git. |
| M02 | `0005eff`, `2bfdb45`, `29ac29a` pour le notebook, la publication documentée et les visuels. |
| M03 | Aucune attribution à partir des références disponibles. Demander les artefacts réseau et les preuves de démonstration. |
| M04 | `8befc1f` pour le package, les données préparées par le pipeline, le modèle, les tests et le bilan. |
| M05 | `16a4e24` pour l’acquisition, le calcul et les deux chemins WFS. |
| M06 | `213c495`, `8fcb09e`, fusion `2c44e97`, `6b28871` pour chaînes, tests, documentation, audit raster et préparation de publication. La variante 01 existe dans l’index. |

L’historique accessible comprend 18 commits. Il établit la provenance relative des fichiers et des changements. Il ne mesure pas le travail mené dans des comptes ArcGIS, sur d’autres clones ou dans des artefacts non versionnés.

## Commandes de preuve

```powershell
git status --porcelain=v2 --branch
git remote -v
git branch -avv
git for-each-ref refs/heads refs/remotes
git log --all --oneline --graph --decorate
git log --all --format='%h | %an | %ad | %s' --date=short
git diff --stat
git diff --cached --stat
git ls-files
git ls-tree -r --name-only origin/main
git rev-list --left-right --count origin/main...origin/hadil
git diff --name-status origin/main...origin/hadil
git merge-tree 2c44e97 origin/main origin/hadil
```
