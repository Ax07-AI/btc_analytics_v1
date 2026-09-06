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

## P8 — Pattern Validation & Calibration [~]

### P8A — Backend diagnostics [x]

- comparaison `p5_pivots` vs `zigzag_p7c` avec les mêmes règles P5.v2 ;
- candidats acceptés et rejetés ;
- raisons de rejet ordonnées ;
- métriques ATR / trendlines / symétrie / convergence ;
- distinction règle acceptée vs déduplication P5 ;
- snapshot versionné `p8.v1` ;
- API de status/candidates/summary ;
- aucune modification du registry P5 de production.

Tag : `p8a-pattern-calibration-backend` (`323c0fb`).

### P8B — Frontend inspection [~]

Lot frontend prêt pour validation locale :

- onglet Calibration dans le panneau inférieur P7D ;
- status + résumé comparatif P5/ZigZag ;
- filtres source / accepté-rejeté / famille / pattern ;
- liste et inspecteur de candidats ;
- raisons de rejet, flags et métriques P8A ;
- distinction candidat P5 accepté mais supprimé par déduplication ;
- navigation candidat → fenêtre historique du chart ;
- overlay candidat séparé des patterns P5 de production ;
- timestamps géométriques / confirmation / détection visibles ;
- aucun changement backend ni registry P5.

Tag prévu : `p8b-pattern-calibration-frontend`.

### P8C — Calibration production [ ]

Seulement après inspection d'un corpus : proposer et tester d'éventuels changements de seuils/quality score ou une nouvelle version de registry.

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
- [x] validation locale `make frontend-check`
- [x] fonctions P7B intégrées dans le workbench chart-first

### P7B.1 — Chart-first UX corrective pass

- [x] Workbench 3 colonnes sur desktop
- [x] Chart permanent au centre
- [x] Contrôles P4/P5 dans sidebar gauche
- [x] Builder P6/P7 dans sidebar droite
- [x] Résultats / occurrences / explorer dans panneau inférieur
- [x] `make frontend-check` local
- [x] smoke tests P6B/P7B sans régression

Périmètre frontend uniquement. Une fois validé, P7B peut être commit/tagué comme jalon final du Context Explorer frontend.

### P7C — ZigZag

- [x] P7C-A backend causal ATR14 × 2.0 — tag `p7c-a-zigzag-backend` (`1e1da7d`)
- [x] P7C-B frontend overlay — `make frontend-check` validé

### P7D — Workbench UX polish

- [x] sidebars redimensionnables sur desktop
- [x] panneau inférieur redimensionnable
- [x] repli/déploiement indépendant
- [x] préférences de layout persistées dans `localStorage`
- [x] raccourcis Alt+1 / Alt+2 / Alt+3 / Alt+0
- [x] `make frontend-check` local
- [x] commit/tag `p7d-workbench-ux` (`4b6ffb5`)

P7D reste frontend uniquement. La phase suivante recommandée est P8 Pattern Validation & Calibration.

### P8B — Pattern Calibration Frontend

- [x] client TypeScript `/pattern-calibration/*`
- [x] onglet Calibration intégré au workbench chart-first
- [x] snapshot P5/ZigZag et comparaison par pattern
- [x] filtres serveur des candidats
- [x] détail rejet / métriques / points causaux
- [x] navigation et focus chart d'un candidat
- [x] overlay diagnostic dédié sans recalcul de pattern
- [ ] `make frontend-check` local
- [ ] smoke tests visuels BTCUSDC `1d`, puis `4h` et `1h` si snapshots P8A disponibles
- [ ] commit/tag `p8b-pattern-calibration-frontend`
