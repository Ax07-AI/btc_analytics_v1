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
Backend P5.v2 + UI de focus validés et figés. La détection sera recalibrée plus tard via une phase dédiée faux positifs / faux négatifs.

Tag : `p5-chart-patterns`.

## P6 — Analytical Context & Forward Outcomes [~]

### P6A — Backend [x]

Context resolver `p6.v1`, sequence resolver `p6.v1`, anchors figés, forward outcomes multi-horizon, excursions, temps aux extrêmes, first-hit, censure, gaps futurs, statistiques descriptives, `analysis_runs` et API.

Tag : `p6a-forward-analysis-backend` (`43e1b79`).

### P6B — Frontend [~]

Lot implémenté, validation locale requise :

- builder contexte ;
- builder séquence ;
- conditions indicateur / event / pattern ;
- horizons / seuils first-hit / plage / max occurrences ;
- résultats agrégés ;
- inspection par horizon ;
- censure et provenance proxy visibles ;
- garde-fou petits échantillons.

Tag prévu après validation : `p6b-forward-analysis-frontend`.

## P7 — Pattern Validation & Calibration [ ]

Corpus d'exemples, faux positifs/faux négatifs, audit ChartSchool pattern par pattern, calibration multi-timeframe, quality score et visual regression.

## P8 — Analytical Explorer hardening [ ]

Comparaisons de sous-contextes, baseline descriptive, navigation occurrence → chart, pagination, exports éventuels et caches mesurés.

## P9 — Performance & hardening [ ]

Benchmark full history `1m`, batch SQL forward si nécessaire, E2E, backup/restore et audit causalité/reproductibilité.

## Hors scope

Stratégies, backtests, scanner, trades, positions, PnL et ML.
