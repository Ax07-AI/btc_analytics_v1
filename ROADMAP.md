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
