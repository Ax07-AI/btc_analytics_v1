# P2.1 — Structural gaps

Ce patch s'applique par-dessus le projet P2 actuel et ne touche pas au frontend.

## 1. Copier le patch

Extraire le contenu à la racine de `btc_analytics_bootstrap` en acceptant le remplacement des fichiers.

## 2. Migration

```powershell
make migrate
```

La migration `0003_structural_gaps` ajoute :

- `structural_gap_count` ;
- `unexpected_gap_count`.

## 3. Validation

```powershell
make backend-check
make market-backfill TIMEFRAME=1d
```

Résultat attendu pour l'état historique observé de BTCUSDC/1d :

```text
gap_count = 163
structural_gap_count = 163
unexpected_gap_count = 0
historical_complete = true
```

Puis vérifier :

```text
GET /api/v1/market/gaps?timeframe=1d
```

Le gap doit avoir `kind: "structural"`.
