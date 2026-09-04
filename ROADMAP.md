# Roadmap

La roadmap est séquentielle. Chaque phase doit laisser le projet cohérent, testable et documenté.

## P0 — Documentation & contrats [x]

Vision, périmètre, architecture, modèle métier, stockage, API, causalité, tests, conventions IA et `CURRENT_STATE.md`.

## P1 — Bootstrap technique [x]

FastAPI, Next.js, pnpm, shadcn/ui, PostgreSQL, Alembic, health checks, lint/typecheck/tests et commandes de développement.

## P2 — Market Data Binance [x]

Backfill, sync incrémentale, idempotence, gaps, continuité BTCUSDC, provenance native/proxy et API market data.

Tag : `p2-market-data`.

## P3 — Market UI [x]

TradingView Lightweight Charts™, chandeliers/volume, sélection timeframe, chargement progressif, inspection OHLC/provenance et shadcn/ui.

Tag : `p3-market-ui`.

## P4 — Indicators & Events [~]

**Objectif** : créer puis exposer le socle analytique technique canonique.

### P4A/P4B — backend [x]

- registry d'indicateurs versionné ;
- SMA/EMA, RSI/Stoch RSI/ROC/MACD, ATR/Bollinger, ADX/DMI, volume/OBV/MFI/CMF/VWAP, Donchian/rolling levels et dérivés ;
- warm-up explicite ;
- persistance `indicator_snapshots` ;
- registry d'événements ;
- crosses/seuils/breakouts descriptifs ;
- persistance `technical_events` ;
- API `/analysis/*` ;
- tests de calcul, détection, service et API.

### P4.2 — markers / stabilité chart [x]

- correction du chart noir après toggle ;
- sélection individuelle des markers contextuels.

### P4.3 — Indicator UI [~]

- registries frontend synchronisés avec FastAPI ;
- SMA/EMA individuelles ;
- RSI, Stoch RSI, ROC, MACD ;
- ATR ;
- ADX / +DI / -DI ;
- volume, Volume SMA, ratio, OBV, MFI, CMF, rolling VWAP ;
- Bollinger, Donchian, rolling highs/lows ;
- panes dynamiques ;
- métriques dérivées sous le chart ;
- markers ROC, ADX/DMI, volume et MFI ;
- conservation du zoom/plage lors des toggles.

**À valider avant tag P4 final** : `frontend-check` puis inspection visuelle sur `1d`.

Tag prévu/final : `p4-indicators-events`.

## P5 — Chart Patterns

**Objectif** : détecter des structures de prix causales et explicables.

Livrables :

- pivots/swing points ;
- modèle d'instance de pattern ;
- états `forming`, `confirmed`, `invalidated`, `expired` lorsque pertinent ;
- géométrie sérialisée ;
- double top/bottom, triangles, head & shoulders/inverse après définition déterministe ;
- overlays frontend ;
- tests de causalité.

## P6 — Contextes & séquences

**Objectif** : composer indicateurs, events et patterns.

Livrables :

- conditions sur valeurs à T ;
- opérateurs AND/OR simples ;
- événements obligatoires/facultatifs ;
- pattern actif/confirmé ;
- séquences ordonnées avec fenêtre maximale en bougies ;
- résolution d'anchors historiques.

## P7 — Forward Price Analysis

**Objectif** : mesurer ce qui s'est produit après un anchor sans transformer l'outil en backtest.

Livrables :

- rendement à horizons en bougies ;
- MFE/MAE ;
- drawdown/excursions ;
- temps au high/low ;
- first-hit de seuils ;
- occurrences censurées en fin d'historique ;
- agrégations statistiques.

Règle : aucune information future ne participe à la sélection de l'anchor.

## P8 — Explorateur analytique

Builder de contextes/séquences, occurrences, tableaux, distributions, statistiques descriptives et navigation d'un résultat vers le chart.

## P9 — Hardening

Optimisation des requêtes et calculs, checkpoint incrémental si requis par les benchmarks, caches/pagination, backup/restore, métriques, E2E, audit causalité/reproductibilité.

## Règle d'évolution

Toute nouvelle idée est classée : phase courante, future compatible ou hors scope. Stratégie, backtest, scanner et ML restent hors scope tant que `PROJECT.md` n'est pas officiellement modifié.
