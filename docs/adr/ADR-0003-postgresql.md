# ADR-0003 — PostgreSQL comme stockage canonique V1

- **Statut** : Accepté

## Contexte

La V1 doit stocker plusieurs millions de bougies et des données dérivées, offrir des contraintes d'unicité et permettre des jointures analytiques sans multiplier les technologies.

## Décision

Utiliser PostgreSQL comme stockage canonique unique en V1.

## Raisons

- modèle relationnel adapté aux événements/contextes ;
- transactions et contraintes ;
- JSONB pour evidence/géométrie ;
- outillage mature avec FastAPI/Python ;
- migrations simples ;
- capacité suffisante pour BTCUSDC V1.

## Alternatives non retenues maintenant

- DuckDB/Parquet : excellent pour analytique local, mais ajoute un second modèle opérationnel si combiné à une DB applicative ;
- TimescaleDB : potentiellement utile, mais extension non nécessaire avant mesure d'un problème réel ;
- SQLite : simplicité forte mais moins adaptée à l'évolution prévue des requêtes concurrentes et analytiques.

## Conséquences

Mesurer les performances avant d'ajouter une couche de stockage supplémentaire.
