# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P4 — Indicators & Events`.
- **Statut** : calculs P4.v1 implémentés ; P4.3 complète l'exposition frontend des indicateurs avant P5.
- **Dernier jalon validé** : `p3-market-ui` ; le tag P4 doit être posé/déplacé après validation locale de P4.3.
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

## P4 — Indicators & Events

### Backend P4.v1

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

Events P4.v1 : crosses EMA, prix/EMA200, RSI, MACD, ROC, ADX/DMI, Bollinger, Donchian, volume spike et MFI. Un event reste descriptif : aucune décision d'achat/vente.

### UI P4.3

Le frontend lit les registries `/analysis/indicators/registry` et `/analysis/events/registry` afin de conserver les libellés/familles canoniques côté backend.

Contrôles disponibles :

- **Tendance** : SMA20/50/100/200, EMA9/20/50/100/200 ;
- **Momentum** : RSI, Stoch RSI K/D, ROC, MACD/signal/histogramme ;
- **Volatilité** : ATR, Bollinger upper/mid/lower ;
- **Force** : ADX, +DI, -DI ;
- **Volume** : volume brut, SMA20 volume, ratio volume, OBV, MFI, CMF, rolling VWAP20 ;
- **Structure** : Donchian upper/lower, previous highs/lows 20/50/100.

Les métriques dérivées restent inspectables sous le chart : ATR%, BB width/position, Donchian position, volume ratio, distances EMA, slopes EMA et distances au high/low.

Les panes TradingView sont créés à la demande. Un changement de série réhydrate immédiatement le chart et restaure la plage visible afin d'éviter le bug d'écran noir et la perte de zoom.

Les markers sont contextuels : un type d'event n'est proposé que si les séries nécessaires à son interprétation sont actives. P4.3 couvre désormais EMA, RSI, MACD, ROC, ADX/DMI, Bollinger, Donchian, volume et MFI.

## Migration attendue

```text
0005_indicators_events
```

P4.3 n'ajoute aucune migration.

## Validation locale requise

```text
make frontend-check
```

Puis lancer backend + frontend et vérifier les toggles, panes, markers et conservation du zoom sur un timeframe déjà calculé, idéalement `1d`.

## Limite consciente P4.v1

Le calcul est actuellement un **rebuild déterministe complet par timeframe**. Ne pas lancer automatiquement plusieurs millions de bougies `1m` avant benchmark local de temps et de taille PostgreSQL. Le checkpoint/incrémental exact sera ajouté si les mesures l'exigent.

## Prochaine phase après validation

`P5 — Chart Patterns` : pivots/swing points puis premières figures chartistes causales et explicables.

## Interdictions de scope

Ne pas introduire : stratégie, backtest, scanner, position, trade, PnL, ML ou signal d'achat/vente.
