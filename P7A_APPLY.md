# P7A — Context Explorer Backend

## Périmètre

Backend uniquement. Le lot ne contient aucun fichier `frontend/`.

P7A ajoute :

- définitions analytiques sauvegardées ;
- révisions immuables + contrôle `expected_revision` ;
- duplication avec filiation ;
- archivage réversible ;
- exécution d'une révision sauvegardée ;
- filtre de provenance d'anchor ;
- listing des runs ;
- comparaison descriptive de 2 à 8 runs ;
- migration `0008_context_explorer`.

## Application

Extraire le ZIP à la racine du dépôt, puis :

```powershell
make migrate
make backend-check
```

Résultat de référence du lot reconstruit :

```text
45 tests PASS
Python compileall PASS
Alembic 0001 → 0008 PASS
Alembic 0008 → 0007 PASS
Alembic 0007 → 0008 PASS
```

Ruff/mypy doivent être validés dans ton environnement `uv`, comme pour les lots précédents.

## Smoke test 1 — créer une définition

Dans Swagger : `POST /api/v1/analysis/definitions`

```json
{
  "name": "EMA20/50 + RSI 50-60",
  "description": "Contexte P6 sauvegardé",
  "timeframe": "1d",
  "context": {
    "timeframe": "1d",
    "anchor": {
      "kind": "event",
      "event_type": "ema_20_cross_50_up"
    },
    "conditions": [
      {
        "kind": "indicator",
        "indicator_key": "rsi_14",
        "op": "between",
        "min_value": 50,
        "max_value": 60
      }
    ],
    "max_occurrences": 500
  },
  "horizons": [1, 3, 5, 10, 20],
  "first_hit_up_pct": 2,
  "first_hit_down_pct": 2,
  "anchor_provenance_filter": "all"
}
```

Attendu : `current_revision = 1`.

## Smoke test 2 — exécuter la définition

Avec la `definition_key` retournée :

`POST /api/v1/analysis/definitions/{definition_key}/run`

```json
{
  "persist_run": true
}
```

Sur les données `1d` utilisées pour valider P6A, ce contexte doit retrouver 5 occurrences lorsque le filtre de provenance vaut `all`.

Le `run_key` créé doit ensuite retourner via `GET /api/v1/analysis/runs/{run_key}` :

```text
saved_definition_key      = definition_key
saved_definition_revision = 1
anchor_provenance_filter  = all
```

## Smoke test 3 — nouvelle révision

`PUT /api/v1/analysis/definitions/{definition_key}` en renvoyant la définition complète avec :

```json
{
  "expected_revision": 1
}
```

et, par exemple, `anchor_provenance_filter = "native_only"`.

Attendu : `current_revision = 2`.

Un second PUT avec `expected_revision = 1` doit retourner HTTP 409.

## Smoke test 4 — historique et duplication

```text
GET  /api/v1/analysis/definitions/{definition_key}/revisions
POST /api/v1/analysis/definitions/{definition_key}/duplicate
```

Exemple duplicate :

```json
{
  "name": "EMA20/50 + RSI — variante",
  "revision": 1
}
```

La copie doit avoir `current_revision = 1` et conserver `parent_definition_key` + `parent_revision`.

## Smoke test 5 — comparaison

Créer/persister au moins deux runs puis :

`POST /api/v1/analysis/compare-runs`

```json
{
  "run_keys": [
    "RUN_KEY_A",
    "RUN_KEY_B"
  ]
}
```

Vérifier :

- `comparable_horizons` = intersection des horizons ;
- une entrée par run et horizon ;
- warnings si provenance/timeframe/versions diffèrent ;
- aucun classement buy/sell ou « meilleur contexte ».

## Commit/tag après validation

```powershell
git add .
git commit -m "feat: add versioned context explorer backend"
git tag p7a-context-explorer-backend
```
