# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P4 — Indicators & Events`.
- **Statut** : lot P4 implémenté ; validation locale requise sur `1d` avant tag.
- **Dernier jalon validé** : `p3-market-ui`.
- **Instrument canonique** : Binance Spot `BTCUSDC`.
- **Backend** : FastAPI + SQLAlchemy + Alembic.
- **Frontend** : Next.js + TypeScript + pnpm + shadcn/ui Base UI + TradingView Lightweight Charts™.
- **Base** : PostgreSQL local via Compose.
- **Patterns / contextes / séquences / forward analysis** : non implémentés volontairement.

## Jalons validés

### P2 — Market Data

- backfill et sync Binance ;
- idempotence ;
- intégrité/gaps ;
- continuité historique contrôlée ;
- provenance `native` / `synthetic_proxy` ;
- proxy `BTCBUSD` pour le trou historique ;
- tag : `p2-market-data`.

### P3 — Market UI

- chandeliers BTCUSDC réels ;
- volume ;
- sélection timeframe ;
- chargement historique par fenêtres ;
- inspection OHLC/provenance ;
- TradingView Lightweight Charts™ ;
- shadcn/ui ;
- tag : `p3-market-ui`.

## P4 implémenté dans ce lot

### Indicators P4.v1

Registry versionné avec :

- SMA 20/50/100/200 ;
- EMA 9/20/50/100/200 ;
- RSI14 + delta ;
- Stoch RSI 14/14/3/3 ;
- ROC12 ;
- MACD 12/26/9 ;
- ATR14 + ATR% ;
- Bollinger 20/2 + width/position ;
- ADX14, +DI, -DI ;
- Volume SMA20 + ratio ;
- OBV ;
- MFI14 ;
- CMF20 ;
- rolling VWAP20 ;
- Donchian20 précédent ;
- rolling highs/lows 20/50/100 ;
- distances et slopes dérivées.

Les valeurs sont calculées uniquement sur bougies closes. Les warm-ups sont `null` et ne sont jamais remplis avec des données futures.

### Events P4.v1

Registry versionné avec notamment :

- crosses EMA 9/20, 20/50, 50/200 ;
- close/EMA200 ;
- seuils RSI ;
- MACD cross / histogram zero ;
- ROC zero ;
- ADX25 et DMI ;
- breaks Bollinger ;
- breaks Donchian20 ;
- volume spike ;
- seuils MFI.

Un event reste descriptif : aucune décision d'achat/vente.

### UI P4

- EMA20/50/200 activées par défaut ;
- toggles Bollinger / Donchian / RSI / MACD / markers ;
- panes TradingView pour RSI et MACD ;
- markers d'événements sur les chandeliers ;
- cartes de valeurs RSI, ADX, ATR%, volume ratio, MFI, CMF, BB width et distance EMA200 ;
- provenance des bougies/snapshots/events conservée.

## Migration attendue

```text
0005_indicators_events
```

Elle ajoute :

- `indicator_snapshots` ;
- `technical_events`.

## Validation locale requise

```text
make backend-install
make migrate
make backend-check
make frontend-check
make analysis-build TIMEFRAME=1d
```

Puis lancer backend + frontend et vérifier le chart `1d`.

## Limite consciente P4.v1

Le calcul est actuellement un **rebuild déterministe complet par timeframe**. Ne pas lancer automatiquement plusieurs millions de bougies `1m` avant benchmark local de temps et de taille PostgreSQL. Le checkpoint/incrémental exact est la prochaine optimisation si les mesures l'exigent.

## Prochaine phase après validation

`P5 — Chart Patterns` : pivots/swing points puis premières figures chartistes causales et explicables.

## Interdictions de scope

Ne pas introduire : stratégie, backtest, scanner, position, trade, PnL, ML ou signal d'achat/vente.
