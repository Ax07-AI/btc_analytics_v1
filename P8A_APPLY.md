# P8A — Pattern Validation & Calibration Backend

## Périmètre

Backend uniquement. Aucun fichier frontend.

P8A n'altère pas le moteur P5.v2 de production : il construit un snapshot diagnostique séparé en appliquant les mêmes règles aux pivots P5 et aux swings ZigZag P7C.

## Application

Extraire le ZIP à la racine du projet puis :

```powershell
make migrate
make backend-check
```

La migration attendue est :

```text
0009_zigzag -> 0010_pattern_calibration
```

## Prérequis de données

Pour chaque timeframe à calibrer, les deux couches structurelles doivent déjà être construites :

```powershell
make patterns-build TIMEFRAME=1d
make zigzag-build TIMEFRAME=1d
```

Puis :

```powershell
make patterns-calibrate TIMEFRAME=1d
```

## Résultat attendu

Le JSON retourne notamment :

```text
calibration_version = p8.v1
pattern_registry_version = p5.v2
zigzag_registry_version = p7c.v1
p5_candidates
p5_accepted
zigzag_candidates
zigzag_accepted
```

Les nombres P5 et ZigZag n'ont pas à être identiques.

## Smoke tests API

Lancer le backend :

```powershell
make backend-dev
```

Puis dans Swagger :

```text
GET /api/v1/pattern-calibration/status?timeframe=1d
GET /api/v1/pattern-calibration/summary?timeframe=1d
GET /api/v1/pattern-calibration/candidates?timeframe=1d&accepted=false&limit=20
```

Contrôler qu'un candidat rejeté contient :

```text
pivot_source
pattern_type
primary_rejection_reason
rejection_reasons
metrics
points
```

## Interprétation

`accepted=true` signifie que la fenêtre passe les règles P5.v2 avant déduplication causale.

Pour un candidat issu de `p5_pivots`, `metrics.retained_in_p5_registry` indique si le pattern a finalement survécu à la suppression de doublons.

P8A n'est pas un score de vérité et ne classe pas P5 vs ZigZag. L'inspection visuelle P8B est requise avant toute calibration de production.

## Commit proposé après validation

```powershell
git add .
git commit -m "feat: add pattern calibration diagnostics backend"
git tag p8a-pattern-calibration-backend
```
