# ADR-0002 — Séparer contexte causal et outcomes futurs

- **Statut** : Accepté

## Contexte

Le projet doit analyser ce qui se produit après des événements, sans utiliser le futur pour détecter ou sélectionner ces événements.

## Décision

Le pipeline est strictement en deux temps :

1. résoudre les anchors avec l'information disponible à T ;
2. calculer les outcomes avec les bougies après T.

Les patterns conservent un timestamp `known_at`/transition équivalent lorsque leur détection nécessite une confirmation.

## Conséquences

- pas de lookahead silencieux ;
- tests de troncature obligatoires ;
- occurrences proches de la fin de série explicitement incomplètes ;
- l'analyse future ne peut pas filtrer rétroactivement les anchors.
