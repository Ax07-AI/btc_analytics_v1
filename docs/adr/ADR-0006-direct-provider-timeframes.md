# ADR-0006 — Récupérer chaque timeframe directement depuis Binance en V1

- **Statut** : Accepté

## Contexte

Le produit doit analyser plusieurs timeframes issus de Binance. Deux approches sont possibles : récupérer chaque timeframe fournisseur ou reconstruire les timeframes supérieurs depuis une base plus fine.

## Décision

En V1, chaque timeframe configuré est récupéré directement depuis les klines Binance correspondantes et stocké avec sa propre identité.

## Raisons

- correspondance directe avec les séries affichées par la source ;
- ingestion plus simple à expliquer et tester ;
- pas de règles de resampling à définir avant qu'elles soient nécessaires ;
- validation indépendante de chaque timeframe.

## Conséquences

- certaines informations sont redondantes entre timeframes ;
- chaque timeframe doit être synchronisé et contrôlé séparément ;
- une future stratégie de resampling pourra être introduite uniquement par décision explicite et avec comparaison aux données fournisseur.
