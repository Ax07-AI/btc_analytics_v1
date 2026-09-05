# Roadmap

## P0 — Documentation & contrats [x]
## P1 — Bootstrap technique [x]
Tag : `p1-bootstrap`.

## P2 — Market Data Binance [x]
Tag : `p2-market-data`.

## P3 — Market UI [x]

## P4 — Indicators & Events [x]
Tag : `p4-indicators-events`.

## P5 — Chart Patterns [x / expérimental]
Backend P5.v2 + UI de focus validés et figés. La détection sera recalibrée dans une phase dédiée.

Tag : `p5-chart-patterns`.

## P6 — Analytical Context & Forward Outcomes [x]

### P6A — Backend [x]

Context resolver, sequence resolver, anchors figés, forward outcomes multi-horizon, excursions, first-hit, censure, gaps futurs, statistiques descriptives et `analysis_runs`.

Tag : `p6a-forward-analysis-backend` (`43e1b79`).

### P6B — Frontend [x]

Builder contexte/séquence, horizons, first-hit, résultats agrégés, inspection des occurrences, provenance et censure.

Tag : `p6b-forward-analysis-frontend` (`e14d74c`).

## P7 — Context Explorer [~]

### P7A — Backend [~]

Lot implémenté, validation locale requise :

- définitions sauvegardées ;
- révisions immuables ;
- optimistic concurrency `expected_revision` ;
- duplication + filiation ;
- archivage ;
- exécution d'une révision ;
- filtre provenance anchor ;
- liaison run ↔ définition/révision ;
- listing runs ;
- comparaison descriptive multi-runs.

Tag prévu : `p7a-context-explorer-backend`.

### P7B — Frontend [ ]

- bibliothèque des définitions ;
- chargement dans le builder ;
- historique/révisions ;
- duplication/archivage ;
- lancement d'une révision ;
- sélection et comparaison de runs ;
- navigation occurrence → chart lorsque pertinente.

## P8 — Pattern Validation & Calibration [ ]

Corpus d'exemples, faux positifs/faux négatifs, audit ChartSchool pattern par pattern, calibration multi-timeframe, quality score et visual regression.

## P9 — Analytical Explorer hardening [ ]

Pagination complète, exports éventuels, caches mesurés, comparaison de sous-contextes et baseline descriptive.

## P10 — Performance & hardening [ ]

Benchmark full history `1m`, batch SQL forward si nécessaire, E2E, backup/restore et audit causalité/reproductibilité.

## Hors scope

Stratégies, backtests, scanner, trades, positions, PnL et ML.

### P7B — Context Explorer Frontend

- [x] bibliothèque de définitions et états active/archived/all
- [x] historique des révisions
- [x] charger une révision dans le builder Forward Analysis
- [x] créer une définition depuis un run persisté
- [x] créer une nouvelle révision depuis un run persisté
- [x] exécuter une révision exacte
- [x] duplication / archivage / réactivation
- [x] navigateur de runs
- [x] comparaison descriptive 2–8 runs
- [x] warnings de comparabilité
- [x] filtre de provenance anchor dans P6B
- [x] navigation occurrence -> chart
- [ ] validation locale `make frontend-check`
- [ ] smoke tests UI puis tag `p7b-context-explorer-frontend`

### P7B.1 — Chart-first UX corrective pass

- [ ] Workbench 3 colonnes sur desktop
- [ ] Chart permanent au centre
- [ ] Contrôles P4/P5 dans sidebar gauche
- [ ] Builder P6/P7 dans sidebar droite
- [ ] Résultats / occurrences / explorer dans panneau inférieur
- [ ] `make frontend-check` local
- [ ] smoke tests P6B/P7B sans régression

Périmètre frontend uniquement. Une fois validé, P7B peut être commit/tagué comme jalon final du Context Explorer frontend.


## P7C — ZigZag [~]

### P7C-A — Backend [x]

- [x] ZigZag causal ATR14 × 2.0
- [x] séparation `pivot_time` / `confirmed_at`
- [x] stockage `zigzag_swings`
- [x] API registry/status/swings
- [x] CLI `zigzag-build`
- [x] tests causalité / OHLC ambigu / provenance
- [x] `make backend-check` local
- [x] build réel `1d` : 262 swings, 131 highs / 131 lows
- [x] tag `p7c-a-zigzag-backend` (`1e1da7d`)

### P7C-B — Frontend [~]

- [x] API adapter + types ZigZag
- [x] ligne ZigZag sur TradingView
- [x] labels HH/LH/HL/LL optionnels
- [x] pivots optionnels
- [x] sidebar causalité pivot / confirmation / amplitude
- [x] intégration chart-first
- [ ] `make frontend-check` local
- [ ] smoke test visuel sur `1d`
- [ ] tag `p7c-b-zigzag-frontend`
