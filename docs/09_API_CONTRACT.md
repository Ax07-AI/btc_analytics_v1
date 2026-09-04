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
