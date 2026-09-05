# P5 — Application et validation

Ce ZIP est un overlay à appliquer sur le commit/tag `p4-indicators-events` validé.

## 1. Copier l'overlay

Extraire le contenu à la racine du dépôt :

```text
E:\Projet-dev\btc_analytics_bootstrap
```

Accepter le remplacement des fichiers présents.

## 2. Migration et checks

```powershell
make backend-install
make migrate
make backend-check
make frontend-check
```

Migration attendue :

```text
0005_indicators_events -> 0006_chart_patterns
```

## 3. Construire P5 sur le timeframe de validation

Commencer uniquement par `1d` :

```powershell
make patterns-build TIMEFRAME=1d
```

Sortie attendue, avec nombres variables :

```json
{
  "symbol": "BTCUSDC",
  "timeframe": "1d",
  "registry_version": "p5.v1",
  "pivots": 123,
  "patterns": 45,
  "transitions": 70,
  "forming": 2,
  "confirmed": 20,
  "failed": 18,
  "invalidated": 5
}
```

Le rebuild est déterministe : une seconde exécution sur le même historique doit produire les mêmes comptes et les mêmes `pattern_key`.

## 4. Vérifier l'API

Backend lancé :

```powershell
make backend-dev
```

Endpoints :

```text
http://localhost:8000/api/v1/patterns/registry
http://localhost:8000/api/v1/patterns/status?timeframe=1d
http://localhost:8000/api/v1/patterns/pivots?timeframe=1d&limit=100
http://localhost:8000/api/v1/patterns?timeframe=1d&limit=100
http://localhost:8000/api/v1/patterns/transitions?timeframe=1d&limit=200
```

Vérifier que :

- `confirmed_at` d'un pivot est postérieur à `pivot_time` ;
- les patterns possèdent `points` et `segments` ;
- leurs transitions sont consultables via `/patterns/transitions` ;
- aucun pattern n'utilise des termes buy/sell/long/short ;
- la provenance est présente.

## 5. Vérifier le frontend

```powershell
make frontend-dev
```

Ouvrir `http://localhost:3000` puis contrôler :

- panneau **Figures chartistes** visible ;
- activation/désactivation des overlays sans écran noir ;
- filtres par famille/type ;
- filtres `Formation / Confirmé / Échec / Invalidé` ;
- toggle `Pivots` ;
- toggle `Markers patterns` indépendant des overlays ;
- conservation du zoom lorsque les indicateurs changent ;
- markers techniques P4 toujours fonctionnels ;
- chargement historique plus ancien fusionne aussi les patterns/pivots.

## 6. Timeframes lourds

Ne pas lancer immédiatement :

```text
make patterns-build-all
```

P5.v1 reconstruit actuellement le timeframe complet en mémoire pour détecter les pivots et structures. Valider `1d`, puis benchmarker `4h` et `1h`. Le `1m` sera optimisé/checkpointé si les mesures l'exigent.

## 7. Git après validation

```powershell
git add .
git commit -m "feat: add causal chart pattern detection"
git tag p5-chart-patterns
```
