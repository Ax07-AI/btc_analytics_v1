# Roadmap

La roadmap est séquentielle. Chaque phase doit laisser le projet cohérent, testable et documenté.

## P0 — Documentation & contrats [x]

Vision, périmètre, architecture, modèle métier, stockage, API, causalité, tests, conventions IA et `CURRENT_STATE.md`.

## P1 — Bootstrap technique [x]

FastAPI, Next.js, pnpm, shadcn/ui, PostgreSQL, Alembic, health checks et checks qualité.

Tag : `p1-bootstrap`.

## P2 — Market Data Binance [x]

Backfill, sync incrémentale, idempotence, gaps, continuité BTCUSDC, provenance native/proxy et API market data.

Tag : `p2-market-data`.

## P3 — Market UI [x]

TradingView Lightweight Charts™, chandeliers/volume, sélection timeframe, chargement progressif et inspection OHLC/provenance.

## P4 — Indicators & Events [x]

- registry d'indicateurs `p4.v1` ;
- indicateurs tendance/momentum/volatilité/force/volume/structure ;
- snapshots versionnés ;
- events descriptifs ;
- API `/analysis/*` ;
- panes et overlays ;
- markers contextuels sélectionnables ;
- UI d'indicateurs complète ;
- stabilité chart/zoom.

Tag : `p4-indicators-events`.

## P5 — Chart Patterns [~]

**Objectif** : détecter et visualiser des structures de prix causales, explicables et lisibles.

### P5A — Methodology & Backend [x]

- audit P5.v1 réalisé ;
- document canonique `docs/CHART_PATTERN_METHODOLOGY.md` ;
- registry `p5.v2` ;
- pivots 3/3 + prominence ATR ;
- tendance préalable pour retournements ;
- géométrie normalisée ATR ;
- contrôle de fit/contraction/parallélisme/apex ;
- breakout et invalidation ATR ;
- quality score géométrique ;
- déduplication causale ;
- tests backend.

**Validé localement sur `1d`** : backend-check vert, registry `p5.v2`, rebuild réussi.

### P5B — Pattern UI [~]

Implémenté :

- rendu TradingView limité à 6 figures hors focus ;
- focus pattern individuel ;
- filtrage qualité/état/type ;
- `confirmed` uniquement par défaut ;
- seuil qualité 70 par défaut ;
- pivots de la figure sélectionnée ;
- markers confirmés uniquement hors focus ;
- zoom automatique sur sélection ;
- panneau de métriques P5.v2 ;
- contrat `docs/CHART_PATTERN_UI.md`.

À valider : `frontend-check` puis inspection visuelle `1d/4h/1h`.

Tag prévu après P5B validé : `p5-chart-patterns`.

## P6 — Contextes & séquences

**Objectif** : composer indicateurs, events et patterns sans regarder le futur.

Livrables :

- conditions sur valeurs d'indicateurs au temps T ;
- AND/OR simples ;
- events obligatoires/facultatifs ;
- statut/transition de pattern ;
- séquences ordonnées avec fenêtre maximale ;
- anchor explicite ;
- résolution de toutes les occurrences historiques.

## P7 — Forward Price Analysis

**Objectif** : mesurer ce qui s'est produit après un anchor sans backtest.

Livrables :

- rendement à horizons en bougies ;
- MFE/MAE ;
- drawdown/excursions ;
- temps au high/low ;
- first-hit ;
- censure des occurrences sans historique futur suffisant ;
- agrégations statistiques.

Règle : aucune information future ne participe à la sélection de l'anchor.

## P8 — Explorateur analytique

Builder de contextes/séquences, occurrences, tableaux, distributions, statistiques descriptives et navigation vers le chart.

## P9 — Hardening

Optimisation, checkpoint incrémental si nécessaire, pagination/caches, backup/restore, E2E et audit de causalité/reproductibilité.

## Règle d'évolution

Toute nouvelle idée est classée : phase courante, future compatible ou hors scope. Stratégie, backtest, scanner et ML restent hors scope tant que `PROJECT.md` n'est pas officiellement modifié.
