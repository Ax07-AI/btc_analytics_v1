# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P2 — Market Data Binance`.
- **Statut** : implémentation P2 livrée ; validation locale PostgreSQL + Binance à effectuer avant P3.
- **Instrument canonique** : Binance Spot `BTCUSDC`.
- **Backend** : FastAPI + SQLAlchemy + Alembic.
- **Frontend** : Next.js + TypeScript + pnpm + shadcn/ui + TradingView Lightweight Charts™.
- **Base** : PostgreSQL local via Compose.
- **Ingestion Binance** : implémentée.
- **Indicateurs / events / patterns / forward analysis** : non implémentés volontairement.

## P2 implémenté

### Market data

- client REST public Binance ;
- `BTCUSDC` validé via `exchangeInfo` ;
- support des intervalles natifs Binance ;
- defaults configurés : `1m,5m,15m,1h,4h,1d` ;
- backfill historique paginé par 1000 ;
- curseur de reprise commité page par page ;
- upsert idempotent ;
- persistance de la bougie ouverte avec `is_closed=false` ;
- synchronisation incrémentale ;
- détection des gaps ;
- tentative de réparation des gaps ;
- retry/backoff Binance sur rate limit et erreurs serveur.

### Stockage

Migration `0002_market_data` :

- `candles` ;
- `market_data_coverage`.

Identité canonique candle :

```text
(source, symbol, timeframe, open_time)
```

### API

- `GET /api/v1/market/timeframes`
- `GET /api/v1/market/candles`
- `GET /api/v1/market/gaps`
- `POST /api/v1/market/sync`

### CLI

```text
make market-backfill TIMEFRAME=1h
make market-backfill-all
make market-sync TIMEFRAME=1h
make market-sync-all
make market-repair TIMEFRAME=1h
make market-repair-all
```

## Validation déjà effectuée dans l'environnement de génération

- tests Python : `12 passed` ;
- compilation Python : OK ;
- migrations `0001 -> 0002` validées sur SQLite de contrôle ;
- installation `uv sync` non vérifiable dans cet environnement faute d'accès réseau PyPI ;
- validation réelle contre Binance et PostgreSQL local à faire sur la machine de développement.

## Validation locale à faire maintenant

Depuis la racine du projet :

```text
make db-up
make backend-install
make migrate
make backend-test
```

Puis tester d'abord un timeframe court :

```text
make market-backfill TIMEFRAME=1d
```

Vérifier :

```text
GET /api/v1/market/timeframes
GET /api/v1/market/candles?timeframe=1d&limit=20
GET /api/v1/market/gaps?timeframe=1d
```

Après validation du mécanisme, lancer les autres timeframes. Éviter de commencer par tous les timeframes simultanément avant d'avoir validé `1d` ou `1h`.

## Prochaine phase après validation

`P3 — Visualisation des chandeliers` :

- page Market réelle ;
- lecture de `/market/candles` ;
- sélection timeframe ;
- TradingView Lightweight Charts ;
- volume ;
- chargement progressif par plage ;
- shadcn/ui pour les contrôles.

## Interdictions de scope toujours actives

Ne pas introduire : stratégie, backtest, scanner, position, trade, PnL, ML ou « signal d'achat/vente ».

## Règle IA

Avant toute modification : lire `PROJECT.md`, `CURRENT_STATE.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `AI_INSTRUCTIONS.md` et la documentation métier de la phase.

À la fin de chaque lot : mettre à jour ce fichier avec ce qui a réellement été exécuté/testé, sans transformer une intention en fait.
