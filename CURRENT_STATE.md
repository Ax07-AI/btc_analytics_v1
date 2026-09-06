# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P8B — Pattern Validation & Calibration Frontend`.
- **Statut** : P8A validé et figé ; lot frontend P8B prêt pour validation locale, sans changement backend ni règles P5.v2.
- **Dernier jalon validé** : `p8a-pattern-calibration-backend` (`323c0fb`).
- **Instrument canonique** : Binance Spot `BTCUSDC`.
- **Backend** : FastAPI + SQLAlchemy + Alembic.
- **Frontend** : Next.js + TypeScript + pnpm + shadcn/ui + TradingView Lightweight Charts™.
- **Base** : PostgreSQL local via Compose.
- **Stratégie / backtest / scanner / ML** : hors scope.

## Jalons validés

- P1 Bootstrap — tag `p1-bootstrap`.
- P2 Market Data — tag `p2-market-data`.
- P3 Market UI — validé fonctionnellement.
- P4 Indicators & Events — tag `p4-indicators-events`.
- P5 Chart Patterns — tag `p5-chart-patterns`; moteur P5.v2 utilisable mais expérimental et à recalibrer plus tard.
- P6A Forward Analysis Backend — tag `p6a-forward-analysis-backend` (`43e1b79`).
- P6B Forward Analysis Frontend — tag `p6b-forward-analysis-frontend` (`e14d74c`).
- P7A Context Explorer Backend — tag `p7a-context-explorer-backend` (`3b0d7f7`).
- P7C-A ZigZag Backend — tag `p7c-a-zigzag-backend` (`1e1da7d`).
- P7C-B ZigZag Frontend — tag `p7c-b-zigzag-frontend` (`777100b`).
- P7D Workbench UX — tag `p7d-workbench-ux` (`4b6ffb5`).
- P8A Pattern Calibration Backend — tag `p8a-pattern-calibration-backend` (`323c0fb`).

## P6 — analytique validée

### Context / Sequence

- context resolver `p6.v1` ;
- sequence resolver `p6.v1` ;
- anchors figés avant toute lecture future ;
- technical events + pattern transitions + conditions indicateurs/events/patterns.

### Forward Analysis

- horizons multi-bougies ;
- forward return ;
- excursions haute/basse ;
- temps vers les extrêmes ;
- first-hit et `ambiguous_same_candle` ;
- censure `end_of_series` ;
- détection `data_gap` ;
- `future_contains_synthetic` ;
- agrégats moyenne/médiane/P25/P75 ;
- `analysis_runs` persistés.

Validation locale P6A : Ruff PASS, mypy PASS sur 70 sources, 40 tests PASS, smoke tests réels contexte/séquence/censure/persistance PASS.

### P6B

Le frontend expose un builder contexte/séquence et les résultats forward. Smoke tests réels validés :

```text
Contexte EMA20/50↑ + RSI14 50..60 : n = 5
Séquence RSI50↑ → EMA20/50↑ <=20 bars : n = 22
H20 séquence : 21 complètes / 22, dernier anchor censuré
```

## P7A — Context Explorer Backend

### Définitions sauvegardées

P7A introduit `analysis_definitions` et `analysis_definition_revisions`.

Une définition sauvegardée contient :

- nom / description ;
- timeframe ;
- contexte OU séquence ;
- horizons ;
- seuils first-hit ;
- filtre de provenance d'anchor ;
- versions des registries au moment de la révision.

Toute modification crée une nouvelle révision immuable. `expected_revision` protège contre les écrasements concurrents.

### Duplication / archivage

- duplication depuis une révision courante ou historique ;
- filiation `parent_definition_key` + `parent_revision` ;
- archivage réversible ;
- aucune suppression destructive en P7A ;
- une définition archivée ne peut pas être révisée tant qu'elle reste archivée.

### Provenance

Le filtre P7A v1 porte sur la provenance de l'anchor :

```text
all
native_only
synthetic_only
```

Il est appliqué après résolution causale des anchors et avant calcul forward. `future_contains_synthetic` reste une mesure P6 distincte et n'est pas requalifiée en censure.

### Runs et comparaison

Un run exécuté depuis une définition stocke :

```text
saved_definition_key
saved_definition_revision
anchor_provenance_filter
```

P7A ajoute aussi :

- listing paginé des runs ;
- comparaison de 2..8 runs ;
- intersection des horizons ;
- alignement des statistiques descriptives ;
- warnings si timeframe, query kind, versions moteur/registries ou provenance diffèrent.

Aucun classement de « meilleur contexte » n'est produit.

### Routes P7A

```text
POST /api/v1/analysis/definitions
GET  /api/v1/analysis/definitions
GET  /api/v1/analysis/definitions/{definition_key}
PUT  /api/v1/analysis/definitions/{definition_key}
GET  /api/v1/analysis/definitions/{definition_key}/revisions
POST /api/v1/analysis/definitions/{definition_key}/duplicate
POST /api/v1/analysis/definitions/{definition_key}/archive
POST /api/v1/analysis/definitions/{definition_key}/run
GET  /api/v1/analysis/runs
POST /api/v1/analysis/compare-runs
```

Migration : `0008_context_explorer`.

Validation du lot reconstruit : 45 tests PASS, compileall PASS, migration `0001→0008→0007→0008` PASS. Ruff/mypy restent à valider dans l'environnement local utilisateur.


## Garde-fous

- une définition est un contrat réutilisable, pas un résultat ;
- un run est une exécution immuable, pas une définition ;
- aucune information future n'entre dans la sélection d'un anchor ;
- aucun buy/sell/position/trade/PnL ;
- les figures P5 restent expérimentales ;
- P7A ne contient aucun fichier frontend.

## P7B — Context Explorer Frontend

Statut : **validé et intégré dans le workbench chart-first**.

Ajouts frontend :

- bibliothèque des définitions P7A ;
- historique des révisions ;
- chargement exact d'une révision dans P6B ;
- sauvegarde d'un run comme définition ;
- création d'une nouvelle révision depuis un run ;
- duplication, archivage et réactivation ;
- exécution d'une révision et résumé des outcomes ;
- navigateur des runs et comparaison 2–8 runs ;
- navigation d'une occurrence vers le chart ;
- filtre `all/native_only/synthetic_only` dans Forward Analysis ;
- interprétation explicite des plages `datetime-local` en UTC.

Aucun changement backend ni migration dans P7B.


### P7B.1 — UI chart-first

Refonte frontend uniquement demandée après smoke tests P7B :

- graphique permanent au centre sur desktop ;
- sidebar gauche pour marché / indicateurs / markers / patterns ;
- sidebar droite pour le builder Forward Analysis ;
- panneau inférieur pour Résultats / Occurrences / Bibliothèque-comparaison ;
- scroll indépendant par zone ;
- chart compact dans le workbench, sans changement de calcul ni d'API ;
- navigation occurrence → chart conservée.

Aucun changement backend ou migration.

## P7C / P7D — Structure et UX

- P7C-A ZigZag Backend : tag `p7c-a-zigzag-backend` (`1e1da7d`), migration `0009_zigzag`, 49 tests backend PASS, ZigZag canonique ATR14 × 2.0 ; sur `1d` : 262 swings, 131 highs, 131 lows.
- P7C-B ZigZag Frontend : tag `p7c-b-zigzag-frontend` (`777100b`) ; overlay ZigZag, labels HH/HL/LH/LL et inspection pivot/confirmation intégrés au workbench chart-first.
- P7D Workbench UX polish : tag `p7d-workbench-ux` (`4b6ffb5`) ; redimensionnement/repli/persistance de la disposition, `make frontend-check` PASS.


## P8A — Pattern Validation & Calibration Backend

P8A introduit une couche diagnostique `p8.v1` qui compare les règles **inchangées** de `p5.v2` sur deux sources de structure :

```text
p5_pivots
zigzag_p7c
```

Le snapshot stocke les candidats acceptés/rejetés, métriques ATR/géométriques, raisons de rejet et l'information `retained_in_p5_registry` pour distinguer détection et déduplication.

Tables :

```text
pattern_calibration_runs
pattern_candidate_diagnostics
```

Migration : `0010_pattern_calibration`.

Routes :

```text
GET /api/v1/pattern-calibration/registry
GET /api/v1/pattern-calibration/status
GET /api/v1/pattern-calibration/candidates
GET /api/v1/pattern-calibration/summary
```

Commande :

```text
make patterns-calibrate TIMEFRAME=1d
```

Garde-fou : P8A ne modifie ni `chart_patterns`, ni `price_pivots`, ni le registry P5 ; aucun outcome P6 n'est utilisé pour accepter/rejeter une figure.


## P8B — Pattern Validation & Calibration Frontend

P8B consomme exclusivement les diagnostics P8A et les projette dans le workbench P7D. Il ne redétecte aucune figure et ne modifie aucun seuil P5.v2.

Ajouts frontend :

- client `/pattern-calibration/status`, `/summary` et `/candidates` ;
- onglet `Calibration` dans le panneau inférieur ;
- compteurs et versions du snapshot ;
- comparaison descriptive P5 pivots ↔ ZigZag P7C par type de pattern ;
- filtres source, acceptation, famille et type ;
- inspection d'un candidat avec raisons de rejet, flags, métriques et points ;
- visibilité de `point.time`, `confirmed_at` et `detected_at` pour préserver la lecture causale ;
- distinction `retained_in_p5_registry=false` pour les candidats acceptés par les règles mais supprimés par déduplication P5 ;
- rechargement d'une fenêtre historique autour du candidat sélectionné ;
- overlay diagnostic sur Lightweight Charts, séparé des patterns P5 de production.

Validation restante : `make frontend-check` puis smoke tests visuels sur les snapshots P8A disponibles.

## CSV market-data handoff — 2026-09-06

Les exports `docs/btc_candles` disposent maintenant de `scripts/fill_csv_gaps.py`
et `scripts/sync_csv_candles.py`. Le remplissage reutilise les archives Binance
Vision et Coinbase BTC-USD pour les interruptions historiques indisponibles chez
Binance. Il a ajoute 1 228 bougies aux CSV ; les quatre timeframes cibles `4h`,
`1d`, `3d` et `1w` sont maintenant continus. Les lignes non natives portent
`provenance=synthetic_proxy`, `source_symbol` et `provenance_note`.
Les commandes `market-sync-csv` et `market-sync-csv-all` mettent a jour la base
puis les CSV.

Le 2026-09-06, la synchronisation Binance a ete executee sur les CSV, puis le
controle de remplissage a confirme l'absence de trous. Les quatre timeframes
cibles se terminent aux ouvertures UTC `2026-09-06 20:00` (`4h`),
`2026-09-06 00:00` (`1d`), `2026-09-04 00:00` (`3d`) et `2026-08-31 00:00`
(`1w`).
