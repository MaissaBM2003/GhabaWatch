# Synthèse exécutive

GhabaWatch permet une **démonstration locale partielle**. L’audit n’a pas établi que les six modules forment un système utilisable de bout en bout. Le code d’intervention/évacuation manque dans les références Git confirmées et la séquence post-incendie a deux définitions d’emprise dans l’état de travail actuel.

| Indicateur | Résultat |
|---|---:|
| Implémentation observable, 45 exigences provisoires | 71,11 % |
| Vérification directe | 21 / 45, soit 46,67 % |
| Dont données réelles / synthétiques | 11 / 10 |
| Couverture des dimensions pondérées | 90 % |
| Score moyen des modules | 50,81 / 100 |
| Liens intermodules vérifiés | 0 / 10 |
| Problèmes critiques / prioritaires | 2 P0 / 8 P1 |

Les deux suites des branches auditées ont donné **50 réussites et trois tests réseau opt-in ignorés**. La vérification séparée du M06 d’`origin/main` donne **37 réussites et trois ignorés**. Quatre exécutions des trois notebooks M06 ont réussi en environnement isolé. Le réglage `MPLBACKEND=Agg` a résolu deux échecs de rendu du premier lancement. L’énoncé SUP’COM original était indisponible. Les chiffres qualifient les artefacts, sans mesurer l’effort individuel.

| Membre | Branche de preuve | Impl. | Note | Vérification et déploiement |
|---|---|---:|---:|---|
| 1 Signalement | `origin/feature/signalement-citoyen` | 70,00 % | 57,35 | XLSForm inspecté, 25 signalements fictifs. Apps d’équipe à vérifier depuis leurs comptes. |
| 2 Météo | `origin/p2-danger-meteo` | 71,43 % | 53,75 | Formule seule testée en synthétique, archive joignable. Instant Apps décrit, accès institutionnel requis. |
| 3 Intervention | Aucune identifiée | 0,00 % | 0,00 | Aucun livrable examiné pour l’intervention. Situation hors dépôt inconnue. |
| 4 IA | `origin/hadil` | 83,33 % | 68,75 | 9 tests réussis. Résultats auteur 2025 très limités, test 2026 manquant, aucune publication confirmée. |
| 5 Structurel | `origin/feature/risque-structurel` | 90,00 % | 51,25 | Noyau synthétique vérifié. MNT, artefacts et WFS réels à contrôler. |
| 6 Post-incendie | `origin/feature/post-incendie-alerte` | 82,35 % | 73,75 | Recalculs FIRMS, Sentinel-2 et OSM. Paquet de publication local, envoi et planification à prouver. |

Sur l’AOI du script, le bilan de Bargou reproduit **95 836 pixels valides, 2 090,12 ha** de changement spectral à dNBR ≥ 0,10 et **3 562 polygones**. Le notebook 01 dans l’index est une variante préexistante qui écrase cette AOI. Le notebook 02 donne alors 2 440,48 ha sur les mêmes acquisitions. Le rejeu FIRMS/OSM reproduit **25 paires** à partir de **60 localités**, avec 25 doublons détectés au second passage et aucun envoi réel. Le 9 décembre, une lecture régionale Living Atlas a donné un résultat frais et vide. Les fichiers prêts à la publication contiennent Severity et Villages. Les trois IDs de couche M06 restent vides dans la configuration.

Avant la soutenance, fournir M03, fixer l’AOI, réunir les références compatibles, contrôler les accès et reprendre les scénarios annoncés depuis le compte lecteur. Réserver l’envoi réel, les mises à jour automatiques et la planification à une mise en service approuvée avec stockage persistant et supervision.

[Rapport complet](FULL_PROJECT_AUDIT.md) · [Vérifications scientifiques](SCIENTIFIC_VALIDATION_REPORT.md) · [Plan priorisé](PRIORITIZED_ACTION_PLAN.md) · [Matrice de démonstration](DEMONSTRATION_READINESS.md).
