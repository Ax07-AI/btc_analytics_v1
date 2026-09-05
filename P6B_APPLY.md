# P6B — Forward Analysis Frontend

## Périmètre

Lot **frontend uniquement**. Il suppose P6A validé et tagué `p6a-forward-analysis-backend`.

Aucun fichier `backend/`, aucune migration et aucun changement de contrat FastAPI.

## Fichiers du lot

```text
frontend/src/components/analysis/ForwardAnalysisPanel.tsx
frontend/src/components/market/MarketWorkspace.tsx
frontend/src/lib/forward-analysis/api.ts
frontend/src/lib/forward-analysis/types.ts
CURRENT_STATE.md
ROADMAP.md
docs/10_FRONTEND.md
P6B_APPLY.md
MANIFEST.txt
```

## Application

Extraire le ZIP à la racine du projet en remplaçant les fichiers existants.

Puis vérifier qu'aucun backend n'a été ajouté par le lot :

```powershell
Get-ChildItem -Recurse backend | Out-Null
```

Le ZIP P6B lui-même ne contient pas de dossier `backend/`.

## Validation statique

```powershell
make frontend-check
```

Attendu :

```text
eslint : PASS
tsc   : PASS
next build : PASS
```

## Validation fonctionnelle

Démarrer FastAPI et le frontend :

```powershell
make backend-dev
```

Dans un second terminal :

```powershell
make frontend-dev
```

Ouvrir l'application puis descendre sous le chart jusqu'à la carte **Forward Analysis**.

### Smoke test A — contexte validé P6A

Le mode `Contexte` est préconfiguré pour :

```text
anchor    : EMA20 croise EMA50 à la hausse
condition : RSI14 entre 50 et 60
horizons  : 1, 3, 5, 10, 20
first-hit : +2 % / -2 %
```

Sur `1d`, avec la base utilisée lors de P6A, attendu :

```text
anchor_count = 5
```

Le tableau doit afficher les occurrences 2019, 2021, 2022 proxy, 2024 et 2025, avec la provenance proxy visible sur 2022.

### Smoke test B — séquence validée P6A

Basculer sur `Séquence`. La configuration par défaut est :

```text
RSI croise 50 à la hausse
  ↓ dans <= 20 bougies
EMA20 croise EMA50 à la hausse
```

Sur `1d`, avec la base utilisée lors de P6A, attendu :

```text
anchor_count = 22
H20 : 21 complètes / 22 total
```

L'anchor du `2026-08-20` doit apparaître censuré à H20 avec `Fin de série` et 14 bougies disponibles.

### Smoke test C — garde-fous UI

Vérifier :

- avertissement `échantillon faible` pour `n < 30` ;
- moyenne, médiane, P25/P75 visibles ;
- first-hit `haut / bas / ambigu / aucun` ;
- censure séparée des résultats complets ;
- `synthetic_proxy` visible sur anchor et futur ;
- changement de timeframe remonte un panneau P6B vierge grâce au remount par `key={timeframe}` ;
- aucun calcul d'indicateur ni de pattern n'est effectué dans le navigateur.

## Notes UX

`Excursion basse` est le libellé utilisé à la place de `baisse maximale`. Une excursion basse peut être positive si le plus bas futur reste au-dessus du close de référence ; l'UI ne doit pas présenter ce cas comme une baisse.

Les dates optionnelles saisies avec `datetime-local` sont converties en ISO UTC avant l'appel API.

## Commit / tag après validation

Ne pas commit/taguer avant `make frontend-check` et les smoke tests.

Quand tout est vert :

```powershell
git add .
git commit -m "feat: add forward analysis explorer frontend"
git tag p6b-forward-analysis-frontend
```
