# Arène de l'IA : 24/12/2026

Test fait sur les cours de ton PC (.cache_entrainement), avec 355 titres et 836 845 prévisions jamais vues, de 09/2016 à 10/2026 (122 mois).
La règle est la même que celle du site : une concurrente n'est déclarée meilleure que si son avance est prouvée (marge d'erreur à 95 % au-dessus de zéro) et présente sur les deux moitiés de la période.

Si on répond toujours « hausse », on a raison 55,5 % du temps sur cette période.

| IA | Bonnes directions | AUC | Écart avec le site (95 %) | Moitiés | Verdict |
|---|---|---|---|---|---|
| **IA du site** | 55,6 % | 0,5283 | — | — | référence |
| Marché + titre (2 questions séparées) | 54,9 % | 0,5064 | −0,0213 [−0,037 ; −0,006] | −/− | **moins bien (prouvé)** |
| Multi-horizon (10, 20 et 40 jours) | 55,8 % | 0,5314 | +0,0009 [−0,002 ; +0,004] | +/+ | pas mieux (pas prouvé) |
| Rendement rapporté au risque | 53,6 % | 0,4984 | −0,0294 [−0,043 ; −0,016] | −/− | **moins bien (prouvé)** |
| 4 graines (moyenne de 4 IA) | 55,6 % | 0,5309 | +0,0003 [−0,003 ; +0,004] | +/+ | pas mieux (pas prouvé) |
| Fusion site + multi-horizon | 55,8 % | 0,5299 | +0,0008 [−0,001 ; +0,002] | +/+ | pas mieux (pas prouvé) |

## Ce que j'en conclus

1. L'IA du site reste en place. Aucune des 5 concurrentes ne la bat de façon prouvée, et deux font nettement moins bien.
2. Multi-horizon est la seule piste qui monte un peu, sur les deux moitiés de la période et 52 % des mois. Mais +0,2 point de bonnes directions reste dans la marge du hasard. Elle mérite d'être retestée chaque mois avec arene_ia.bat.
3. Sur le sens du prix à un mois, l'IA du site fait à peine mieux que répondre toujours « hausse » (55,6 % contre 55,5 % ici). Ses vraies forces sont ailleurs : le risque de chute, l'agitation et les fourchettes (voir BILAN_IA.md).
4. Pour gagner vraiment, il faut des informations que les cours ne contiennent pas : dates de résultats, actualités, chiffres d'entreprise. Le site les enregistre déjà chaque soir. On pourra les tester quand il y aura un an d'historique.

Limites du test : ni la peur du marché (Fear & Greed) ni les séries économiques FRED n'étaient disponibles hors ligne. C'était pareil pour toutes les IA, donc la comparaison reste juste. Les chiffres du site (56,2 %) portent sur une autre liste de titres et une autre période.
