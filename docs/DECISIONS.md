# Journal des décisions

Ce fichier résume les décisions. Les choix architecturaux majeurs disposent aussi d'un ADR.

| ID | Décision | Statut |
|---|---|---|
| D-001 | Repartir de zéro plutôt que migrer l'ancien scanner_crypto_v4 | Acceptée |
| D-002 | Projet analytique uniquement | Acceptée |
| D-003 | Conserver l'étude de la trajectoire future après événement/contexte/séquence | Acceptée |
| D-004 | Bannir stratégie, backtest, scanner et ML du scope actuel | Acceptée |
| D-005 | Backend FastAPI | Acceptée |
| D-006 | Frontend Next.js + TypeScript | Acceptée |
| D-007 | Source V1 Binance Spot BTCUSDC | Acceptée |
| D-008 | UTC comme temps canonique | Acceptée |
| D-009 | PostgreSQL comme stockage canonique V1 | Acceptée |
| D-010 | Les événements persistés reposent sur bougies closes | Acceptée |
| D-011 | Marker = projection UI, pas primitive métier canonique | Acceptée |
| D-012 | Les patterns conservent leurs transitions d'état causales | Acceptée |
| D-013 | Les horizons forward sont exprimés prioritairement en nombre de bougies | Acceptée |
| D-014 | L'ordre intrabougie n'est jamais inventé si high et low touchent deux seuils | Acceptée |
| D-015 | TradingView Lightweight Charts™ comme bibliothèque de chart V1 | Acceptée |
| D-016 | Liste finale des timeframes V1 | Ouverte |
| D-017 | Liste canonique des indicateurs P4.v1 définie dans le registry versionné | Acceptée |
| D-018 | Liste finale des patterns V1 | Ouverte |
| D-019 | Chaque timeframe V1 est récupéré directement depuis Binance, sans resampling canonique | Acceptée |
| D-020 | pnpm est l’unique gestionnaire de paquets frontend | Acceptée |
| D-021 | shadcn/ui est le système de composants UI V1 | Acceptée |
| D-022 | Tous les timeframes natifs Binance sont supportés, activation via `BTC_TIMEFRAMES` | Acceptée |
| D-023 | Defaults P2 : `1m,5m,15m,1h,4h,1d` | Acceptée |
| D-024 | Endpoint market-data public Binance Vision par défaut | Acceptée |
| D-025 | Backfill long via CLI ; HTTP sync réservé à l’orchestration locale explicite | Acceptée |

## Politique

Une décision `Acceptée` peut évoluer, mais son remplacement doit être explicite et daté. Ne jamais modifier rétroactivement le sens d'une décision sans trace.

## Mise à jour du 2026-09-04

- `BTCUSDC` est confirmé comme unique instrument V1.
- `D-015` est fermé avec TradingView Lightweight Charts™ ; voir `ADR-0007`.
- Le bootstrap P1 crée l'infrastructure uniquement ; aucune logique d'indicateur/event/pattern n'est incluse.
- `D-020` et `D-021` ferment les choix de tooling/UI frontend ; voir `ADR-0008`.

- P2 implémente `candles` et `market_data_coverage`; voir `ADR-0009`.
- Le backend supporte tous les intervalles Binance natifs, avec une liste activée configurable.
- Les defaults P2 sont `1m,5m,15m,1h,4h,1d`.

## Mise à jour P2.2 — continuité BTCUSDC

| ID | Décision | Statut |
|---|---|---|
| D-026 | Les bougies natives BTCUSDC restent la source canonique prioritaire ; une bougie synthétique ne peut jamais les écraser | Acceptée |
| D-027 | Le trou structurel 2022-09-29 → 2023-03-12 peut être comblé par un proxy BTCBUSD explicitement marqué `synthetic_proxy` | Acceptée |
| D-028 | Les archives Binance Data Vision sont utilisées pour les marchés historiques/délistés et leur checksum SHA-256 est vérifié | Acceptée |
| D-029 | Les volumes/trades d'une bougie `synthetic_proxy` représentent l'activité du marché proxy BTCBUSD, pas une activité native BTCUSDC | Acceptée |


## Mise à jour P4 — Indicators & Events

| ID | Décision | Statut |
|---|---|---|
| D-030 | P4 regroupe Indicators et Events en deux sous-couches distinctes afin de livrer immédiatement les markers analytiques | Acceptée |
| D-031 | Les warm-ups non définis sont persistés en `null`, sans backfill artificiel | Acceptée |
| D-032 | Donchian20 et rolling highs/lows utilisés pour breakout excluent la bougie courante | Acceptée |
| D-033 | Les snapshots/events propagent la provenance native ou synthetic_proxy | Acceptée |
| D-034 | P4.v1 privilégie un rebuild complet déterministe avant optimisation incrémentale | Acceptée |
| D-035 | Le frontend ne recalcule aucun indicateur et consomme uniquement `/api/v1/analysis/*` | Acceptée |

## Mise à jour P6A — Contextes, séquences et forward outcomes

| ID | Décision | Statut |
|---|---|---|
| D-036 | Un forward outcome ne peut être calculé qu'après gel explicite de la liste d'anchors | Acceptée |
| D-037 | Le prix de référence P6A est le close de la bougie d'anchor | Acceptée |
| D-038 | Les horizons P6A sont exprimés en nombre de bougies | Acceptée |
| D-039 | Les occurrences censurées restent visibles mais sont exclues des statistiques d'horizon complet | Acceptée |
| D-040 | Un double first-hit dans la même bougie OHLC est `ambiguous_same_candle` | Acceptée |
| D-041 | P6A persiste le run et son résumé, pas toutes les matrices détaillées d'outcomes | Acceptée |
| D-042 | P6A.v1 utilise une politique déterministe du chemin antérieur valide le plus proche pour les séquences | Acceptée |

## Mise à jour CSV — 2026-09-06

| ID | Décision | Statut |
|---|---|---|
| D-043 | Les exports CSV peuvent utiliser des proxies explicitement marqués : BTCBUSD agrégé depuis 1d pour les gaps structurels 3d/1w et Coinbase BTC-USD agrégé depuis 1h pour les interruptions Binance 4h ; cela ne modifie pas la source canonique PostgreSQL BTCUSDC | Acceptée |
