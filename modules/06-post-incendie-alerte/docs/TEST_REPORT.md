# Tests du module 06 après remédiation

Exécutions du 9 décembre 2026 sur Windows x64, Python 3.13.5. L’environnement existant a passé `pip check`. Les 63 versions du verrou Windows correspondent aux distributions installées et respectent les contraintes du module. La compilation en mémoire a couvert 32 fichiers Python et 13 cellules de notebooks. Le ZIP Notebook 03 contient 15 fichiers vérifiés. Les précontrôles d’import ArcGIS, de jointure métrique et de lecture du témoin SQLite dans un processus séparé sont passés en local.

| Vérification | Résultat |
|---|---|
| pytest depuis la racine avec le chemin du module | 54 réussis, 3 tests réseau opt-in ignorés, 0 échec (28,03 s) |
| pytest depuis le répertoire du module | 54 réussis, 3 ignorés, 0 échec (28,52 s) |
| Backend non interactif | Aucun `MPLBACKEND` imposé à pytest. La FigureCanvasAgg rend sans fenêtre. Les cas Windows de remplacement et de repli passent. |
| Workflow A | `explore_firms` → `run_burn_pipeline` → `audit_burn` sur une copie des archives et SAFE |
| Workflow B | Notebooks 01 → 02 puis `audit_burn` sur une autre copie des mêmes entrées |
| Workflow C | Nouvelle exécution de 01 → 02 puis `audit_burn` dans le workspace B |
| Équivalence A/B/C | Mêmes SHA-256 de sélection FIRMS, d’AOI, des cinq rasters, du CSV et du GeoJSON de sévérité. Mêmes grilles, tableaux et rapport scientifique. |
| Notebook 03 | Exécuté dans les modes historique et synthétique, avec espaces de sortie isolés |
| Rejeu séparé en deux processus | 25 paires, 25 simulations, zéro envoi. Second processus avec 25 doublons et zéro nouvelle simulation. SQLite live absente des espaces de démo. |
| Seuil strict | 1 500 et 1 999 m donnent une paire. 2 000 et 2 001 m donnent zéro paire. |
| SMTP et ArcGIS | Liste de destinataires, STARTTLS par double, refus et reprise, état pending, verrou de création/mise à jour et historique réservé à l’aperçu contrôlés. |
| Living Atlas en lecture publique | 9 décembre 2026, requête à 18:34:10,111 UTC. Dernière édition 17:54:25,219 UTC, soit 39 min 45 s. `ok_empty`, zéro observation dans la fenêtre et le périmètre interrogés. |

L’accès Windows au répertoire temporaire partagé par l’ancien pytest a échoué lors d’une première tentative. Un `--basetemp` distinct par exécution résout ce blocage et protège les autres fichiers de travail. L’inventaire réseau opt-in conserve ses trois cas (catalogue, Overpass et VIIRS). La sonde Living Atlas a été exécutée séparément en lecture.

## Commandes

Depuis la racine du dépôt.

```powershell
$env:GW_RUN_LIVE_TESTS = '0'
$env:PYTHON_DOTENV_DISABLED = '1'
$gwTmp = Join-Path $env:TEMP ('gw-m06-tests-' + [guid]::NewGuid())
& .\.venv\Scripts\python.exe -m pytest modules/06-post-incendie-alerte/tests -p no:cacheprovider -q -ra --basetemp $gwTmp
```

Depuis `modules/06-post-incendie-alerte`.

```powershell
$gwTmp = Join-Path $env:TEMP ('gw-m06-tests-' + [guid]::NewGuid())
& ..\..\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -ra --basetemp $gwTmp
& ..\..\.venv\Scripts\python.exe -m pip check
```

Les matrices, cartes et validations de la démonstration réelle se trouvent dans `outputs/demo-verifie/`. Les empreintes du dossier de référence sont conservées dans `outputs/reference-pre-remediation/sha256.json`. [Manifeste d’exécution](../outputs/demo-verifie/execution_manifest.json)
