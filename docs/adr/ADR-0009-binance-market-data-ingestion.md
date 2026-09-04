# ADR-0009 — Ingestion Binance Spot market data

- **Date** : 2026-09-04
- **Statut** : Accepté

## Contexte

P2 doit construire une base locale canonique et rejouable de bougies `BTCUSDC` provenant de Binance Spot, sans introduire d'indicateur, d'event ou de logique de trading.

## Décision

1. Les klines sont récupérées via `GET /api/v3/klines` sur l'endpoint public market-data `https://data-api.binance.vision` par défaut.
2. Aucune clé API n'est requise pour cette ingestion publique.
3. Chaque timeframe est récupéré directement depuis Binance ; aucun resampling ne devient canonique.
4. Tous les timeframes natifs Binance sont supportés par le backend ; la liste activée est configurable via `BTC_TIMEFRAMES`.
5. La liste par défaut P2 est `1m,5m,15m,1h,4h,1d` et peut être modifiée sans changement de code.
6. Les prix/volumes sont parsés en `Decimal` et persistés en `NUMERIC(38,18)`.
7. L'identité d'une bougie est `(source, symbol, timeframe, open_time)`.
8. Le backfill est paginé par 1000 klines, commité page par page et conserve un curseur de reprise.
9. Une synchronisation incrémentale repart de la dernière bougie connue afin de rafraîchir proprement une éventuelle bougie encore ouverte.
10. Les gaps restent explicites. Le mode `repair` tente de les récupérer mais ne les invente jamais si Binance ne renvoie aucune donnée.
11. Les réponses `429`, `418` et `5xx` sont retentées avec backoff borné.
12. Une CLI est la voie recommandée pour les longs backfills ; l'endpoint HTTP `/market/sync` est conservé pour les opérations locales explicites.

## Conséquences

- PostgreSQL devient la source locale canonique des bougies récupérées.
- La couverture historique est observable par timeframe.
- Une interruption n'oblige pas à recommencer depuis zéro.
- Les éventuelles périodes `BREAK` ou indisponibles restent visibles comme gaps si Binance ne fournit pas de bougie.
- P2 ne produit aucun dérivé analytique.
