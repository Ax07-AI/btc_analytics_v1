# ADR-0004 — Les markers ne sont pas une primitive métier

- **Statut** : Accepté

## Contexte

Les événements et figures doivent apparaître sur le chart. Il serait facile de créer une table `markers` et de dupliquer la sémantique.

## Décision

Un marker est une projection frontend/API d'un :

- `event` ;
- `pattern_transition`.

Le domaine canonique persiste les faits, pas leur forme graphique.

## Conséquences

- moins de duplication ;
- changement d'icône/couleur sans migration ;
- un event reste exploitable analytiquement même sans UI.
