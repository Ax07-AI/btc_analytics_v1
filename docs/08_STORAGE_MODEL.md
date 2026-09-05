# Modèle de stockage logique

## 1. Tables implémentées en P2

### `candles`

Identité unique :

```text
(source, symbol, timeframe, open_time)
```

Champs P2 :

- `source` (`binance_spot`) ;
- `symbol` (`BTCUSDC`) ;
- `timeframe` ;
- `open_time`, `close_time` ;
- `open`, `high`, `low`, `close` en `NUMERIC(38,18)` ;
- `volume`, `quote_volume` ;
- `trade_count` ;
- `taker_buy_base_volume` ;
- `taker_buy_quote_volume` ;
- `is_closed` ;
- `created_at`, `updated_at`.

Index :

- `(symbol, timeframe, open_time)` ;
- `(symbol, timeframe, is_closed, open_time)`.

### `market_data_coverage`

Une ligne par `(source, symbol, timeframe)` :

- première/dernière bougie ;
- dernière bougie close ;
- compte total / compte closed ;
- `gap_count` = nombre de slots de bougies manquants ;
- `historical_complete` ;
- `backfill_cursor_open_time` ;
- dates du dernier sync et contrôle d'intégrité.

Le curseur de backfill rend l'import historique reprenable après interruption.

## 2. Tables prévues pour les phases suivantes

### `indicator_definitions`

- id ; key ; version ; params JSONB ; outputs ; warm-up ; active flag.

### `indicator_values`

- definition_id ; symbol ; timeframe ; open_time ; component ; numeric value.

### `event_definitions` / `events`

Définitions versionnées et occurrences idempotentes ancrées sur un timestamp.

### `pattern_definitions` / `patterns` / `pattern_transitions`

Instances de figures, géométrie et transitions d'état causales.

### `analysis_queries` / `analysis_runs`

Optionnel plus tard pour sauvegarder/reproduire des analyses de contexte et d'outcomes.

## 3. Ce qui n'existe pas

Aucune table : trades, positions, orders, portfolios, strategies, backtests ou ML datasets.

## 4. JSONB vs colonnes

- colonnes pour identités, temps et champs filtrés ;
- JSONB uniquement pour structures variables futures (evidence, géométrie, paramètres).

## 5. Migrations

- `0001_bootstrap` : baseline sans table métier ;
- `0002_market_data` : `candles` + `market_data_coverage`.

Aucun changement manuel du schéma n'est canonique.

## 6. Provenance P2.2

Migration `0004_candle_provenance` ajoute à `candles` :

- `provenance`: `native` ou `synthetic_proxy` ;
- `source_symbol`: symbole Binance utilisé pour une reconstruction, par exemple `BTCBUSD` ;
- `provenance_note`: justification lisible de la reconstruction.

`market_data_coverage` ajoute :

- `native_candle_count` ;
- `synthetic_candle_count`.

L'identité `(source, symbol, timeframe, open_time)` ne change pas. La règle d'upsert garantit `native > synthetic_proxy`.


## P4 — `indicator_snapshots`

Identité : `(source, symbol, timeframe, open_time, registry_version)`.

Champs structurants : `candle_provenance`, `registry_version`, `values`, timestamps techniques. `values` est JSON/JSONB et contient uniquement nombres finis ou `null` pendant warm-up.

## P4 — `technical_events`

Identité : `(source, symbol, timeframe, open_time, event_type, registry_version)`.

Champs structurants : `event_type`, `family`, `direction`, `candle_provenance`, `payload`. Le payload contient l'evidence minimale de la règle ; le contexte analytique complet reste récupérable via le snapshot du même timestamp.

## P6A — `analysis_runs`

Migration `0007_forward_analysis` ajoute une persistance légère des exécutions analytiques.

Champs :

- `run_key` UUID lisible par API ;
- `source`, `symbol`, `timeframe` ;
- `engine_version` (`p6.v1`) ;
- `query_kind` : `context`, `sequence` ou `anchors` ;
- `definition` JSON/JSONB : snapshot de la requête causale ;
- `horizons` JSON/JSONB ;
- `thresholds` JSON/JSONB ;
- versions des registries Indicators / Events / Patterns ;
- `anchor_count` ;
- `summary` JSON/JSONB ;
- `created_at`.

P6A ne persiste pas chaque cellule d'outcome. Les détails sont retournés par le POST `/analysis/forward` et restent recalculables tant que market data et versions de registry sont conservées.

## P7A — Context Explorer

### `analysis_definitions`

En-tête stable d'une définition réutilisable :

- `definition_key` UUID logique ;
- `source`, `symbol` ;
- `name`, `description` ;
- `query_kind`, `timeframe` ;
- `current_revision` ;
- `is_archived` ;
- filiation optionnelle `parent_definition_key` / `parent_revision` ;
- `created_at`, `updated_at`.

Aucune suppression destructive n'est exposée en P7A.

### `analysis_definition_revisions`

Snapshot immuable de chaque révision :

- `definition_key`, `revision` avec contrainte d'unicité ;
- nom/description au moment de la révision ;
- `query_kind`, `timeframe` ;
- définition JSON du contexte ou de la séquence ;
- horizons et seuils first-hit ;
- `anchor_provenance_filter` ;
- versions indicator/event/pattern registries ;
- `created_at`.

### Extension `analysis_runs`

P7A ajoute :

- `anchor_provenance_filter` avec valeur historique par défaut `all` ;
- `saved_definition_key` nullable ;
- `saved_definition_revision` nullable.

Les runs P6 créés directement restent valides et ont simplement une filiation de définition nulle.


## P8A — Pattern calibration

Migration `0010_pattern_calibration` :

### `pattern_calibration_runs`

Snapshot par `source/symbol/timeframe/calibration_version` avec versions P5/ZigZag et compteurs candidats/acceptés.

### `pattern_candidate_diagnostics`

Une ligne par fenêtre candidate : source de pivots, famille, type, acceptation, statut, points, métriques, raisons de rejet et flags diagnostiques.

Ces tables sont diagnostiques et ne référencent pas les outcomes P6.
