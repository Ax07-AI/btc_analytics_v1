# Contrat API

Préfixe : `/api/v1`.

## 1. Health

- `GET /api/v1/health/live`
- `GET /api/v1/health/ready`

## 2. Market Data — implémenté P2

### `GET /api/v1/market/timeframes`

Retourne les timeframes configurés avec leur couverture connue : bornes, comptes, gaps, complétion historique et dates de contrôle.

### `GET /api/v1/market/candles`

Paramètres :

- `timeframe` obligatoire ;
- `from` optionnel, ISO 8601 avec timezone ;
- `to` optionnel, ISO 8601 avec timezone ;
- `closed_only=true` par défaut ;
- `limit` de 1 à 5000, défaut 1000.

Le symbole est volontairement canonique (`BTCUSDC`) et n'est pas un paramètre libre en V1.

Retour : chandeliers ordonnés par `open_time` croissant.

### `GET /api/v1/market/gaps`

Paramètre : `timeframe`.

Retour : segments manquants avec :

- bougie avant/après le trou ;
- premier/dernier `open_time` manquant ;
- nombre de bougies manquantes.

### `POST /api/v1/market/sync`

Exemple :

```json
{
  "timeframes": ["1h", "4h"],
  "mode": "incremental"
}
```

`timeframes=null` signifie tous les timeframes configurés.

Modes :

- `backfill` ;
- `incremental` ;
- `repair`.

Pour un backfill massif, la CLI locale est recommandée afin de ne pas maintenir une requête navigateur longue.

## 3. Indicators — futur P4

- `GET /api/v1/indicators/definitions`
- `GET /api/v1/indicators/series`

## 4. Events — futur P5

- `GET /api/v1/events/definitions`
- `GET /api/v1/events`

## 5. Patterns — futur P6

- `GET /api/v1/patterns/definitions`
- `GET /api/v1/patterns`

## 6. Context / Sequence / Forward — futur

Routes cibles :

- `POST /api/v1/analysis/resolve`
- `POST /api/v1/analysis/resolve-sequence`
- `POST /api/v1/analysis/forward`

Leur JSON n'est pas figé en P2.

## 7. Règles transverses

- timestamps ISO 8601 UTC ;
- pagination/limites pour listes importantes ;
- logique analytique backend ;
- aucun endpoint backtest/strategy/signal/trade/ML.

## Extension P2.2 — provenance

`GET /api/v1/market/candles` retourne désormais :

- `provenance` ;
- `source_symbol` ;
- `provenance_note`.

Filtre optionnel :

```text
?provenance=native
?provenance=synthetic_proxy
```

`GET /api/v1/market/timeframes` expose également `native_candle_count` et `synthetic_candle_count`.


## P4 — Analysis API

```text
GET /api/v1/analysis/indicators/registry
GET /api/v1/analysis/events/registry
GET /api/v1/analysis/status?timeframe=1d
GET /api/v1/analysis/indicators?timeframe=1d&from=...&to=...&limit=1200
GET /api/v1/analysis/events?timeframe=1d&from=...&to=...&limit=5000
```

`keys` peut être répété sur `/analysis/indicators` afin de réduire les valeurs retournées. `event_types` peut être répété sur `/analysis/events`. Les timestamps de filtre doivent être timezone-aware.

## P6A — Context / Sequence / Forward — contrat canonique

Les anciennes mentions « futur » de ces routes sont supersédées par cette section.

### `POST /api/v1/analysis/resolve`

Exemple :

```json
{
  "timeframe": "1d",
  "range": {"from": "2020-01-01T00:00:00Z", "to": "2026-09-01T00:00:00Z"},
  "anchor": {"kind": "event", "event_type": "ema_20_cross_50_up"},
  "conditions": [
    {
      "kind": "indicator",
      "indicator_key": "rsi_14",
      "op": "between",
      "min_value": 50,
      "max_value": 60
    },
    {
      "kind": "pattern_transition",
      "pattern_type": "ascending_triangle",
      "status": "confirmed",
      "within_previous_bars": 3,
      "min_quality_score": 70
    }
  ],
  "max_occurrences": 500
}
```

Retour : liste d'anchors avec close de référence et evidence des conditions.

### `POST /api/v1/analysis/resolve-sequence`

```json
{
  "timeframe": "1d",
  "steps": [
    {"item": {"kind": "event", "event_type": "rsi_cross_50_up"}},
    {
      "item": {"kind": "event", "event_type": "ema_20_cross_50_up"},
      "within_bars": 5
    }
  ],
  "final_conditions": [
    {"kind": "indicator", "indicator_key": "adx_14", "op": "gt", "value": 25}
  ]
}
```

L'anchor est la dernière étape.

### `POST /api/v1/analysis/forward`

Le body doit fournir exactement **une** source d'anchors : `context`, `sequence` ou `anchors`.

```json
{
  "timeframe": "1d",
  "context": {
    "timeframe": "1d",
    "anchor": {"kind": "event", "event_type": "ema_20_cross_50_up"},
    "conditions": [
      {
        "kind": "indicator",
        "indicator_key": "rsi_14",
        "op": "between",
        "min_value": 50,
        "max_value": 60
      }
    ]
  },
  "horizons": [1, 3, 5, 10, 20],
  "first_hit_up_pct": 2,
  "first_hit_down_pct": 2,
  "persist_run": true
}
```

Retour :

- `run_key` ;
- statistiques par horizon ;
- outcomes détaillés par occurrence ;
- censure explicite `end_of_series` / `data_gap` ;
- provenance future synthétique.

### `GET /api/v1/analysis/runs/{run_key}`

Retourne le snapshot de définition et le résumé persisté du run.

### Contraintes P6A

- timestamps timezone-aware ;
- horizons 1..2000 ;
- max 5000 occurrences ;
- seuils first-hit fournis par paire ;
- aucun outcome futur ne peut participer à la résolution de son anchor.

## P7A — Context Explorer API

### Définitions

```text
POST /api/v1/analysis/definitions
GET  /api/v1/analysis/definitions
GET  /api/v1/analysis/definitions/{definition_key}
PUT  /api/v1/analysis/definitions/{definition_key}
GET  /api/v1/analysis/definitions/{definition_key}/revisions
POST /api/v1/analysis/definitions/{definition_key}/duplicate
POST /api/v1/analysis/definitions/{definition_key}/archive
POST /api/v1/analysis/definitions/{definition_key}/run
```

Le PUT est un **append de révision**, pas un remplacement destructif. Le client fournit `expected_revision`; une divergence retourne HTTP 409.

Le `run` peut cibler une révision historique. S'il persiste le résultat, `analysis_runs` conserve la clé et la révision source.

### Listing de runs

```text
GET /api/v1/analysis/runs
```

Filtres : `timeframe`, `query_kind`, `saved_definition_key`, `limit`, `offset`.

### Comparaison

```text
POST /api/v1/analysis/compare-runs
```

Entrée : 2..8 `run_key` uniques.

Sortie : horizons communs, métadonnées des runs, statistiques alignées et warnings de compatibilité. L'API ne produit aucun score ni classement de performance.

### Provenance

`ForwardAnalysisRequest` accepte désormais :

```text
anchor_provenance_filter = all | native_only | synthetic_only
```

La valeur par défaut `all` préserve totalement le comportement P6B existant.


## P8A — Pattern Calibration API

```text
GET /api/v1/pattern-calibration/registry
GET /api/v1/pattern-calibration/status?timeframe=1d
GET /api/v1/pattern-calibration/candidates?timeframe=1d
GET /api/v1/pattern-calibration/summary?timeframe=1d
```

`candidates` accepte `pivot_sources`, `pattern_types`, `candidate_families`, `accepted` et `limit`. Les diagnostics sont descriptifs et n'altèrent jamais les patterns P5 de production.
