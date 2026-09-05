# P7C-A — ZigZag Backend — Apply

## Périmètre

Backend uniquement. Aucun fichier frontend.

Le lot ajoute le ZigZag causal canonique `p7c.v1` : ATR14 × 2.0, swings confirmés, stockage, API et CLI.

## Application

Extraire le ZIP à la racine du projet en conservant l'arborescence.

Puis :

```powershell
make migrate
make backend-check
```

## Build réel conseillé

Après validation :

```powershell
make zigzag-build TIMEFRAME=1d
```

Résultat attendu : JSON contenant notamment `registry_version: p7c.v1`, le nombre total de swings, highs et lows.

Puis vérifier :

```text
GET /api/v1/zigzag/registry
GET /api/v1/zigzag/status?timeframe=1d
GET /api/v1/zigzag/swings?timeframe=1d&limit=100
```

## Contrôles essentiels

1. `pivot_time <= confirmed_at` pour tous les swings ; en pratique les tests imposent un délai sur les cas couverts.
2. les kinds alternent high/low ;
3. la provenance du pivot et celle de la confirmation sont distinctes ;
4. `confirmed_before` masque les swings non encore observables à cette date ;
5. aucun fichier P5 n'est modifié par ce lot.

## Validation effectuée avant packaging

```text
pytest complet : 49 passed
compileall : PASS
migration 0001→0009 : PASS
migration 0009→0008 : PASS
migration 0008→0009 : PASS
```

Ruff/mypy doivent être confirmés par `make backend-check` dans l'environnement local utilisateur.

## Ne pas taguer immédiatement

Après `backend-check`, construire au moins le `1d` et inspecter quelques swings via Swagger avant commit/tag.
