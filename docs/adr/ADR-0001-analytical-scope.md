# ADR-0001 — Périmètre analytique uniquement

- **Statut** : Accepté

## Contexte

L'ancien projet visait une chaîne quantitative beaucoup plus large incluant stratégie, backtest, recherche et ML. Le nouveau projet veut repartir de zéro et réduire radicalement le périmètre.

## Décision

Le produit actuel sert uniquement à :

- observer les données ;
- calculer des indicateurs ;
- détecter events/patterns ;
- combiner des contextes/séquences ;
- mesurer la trajectoire future après des anchors historiques.

Aucune notion de trading simulé n'est introduite.

## Conséquences

Positives : architecture plus simple, vocabulaire plus clair, moins de couplage.

Contraintes : toute fonctionnalité de stratégie/backtest/ML nécessite une future décision explicite de changement de scope.
