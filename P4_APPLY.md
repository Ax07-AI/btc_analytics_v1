# P4 — Application du lot Indicators & Events

Ce ZIP est un **overlay** à appliquer sur le dépôt validé au tag `p3-market-ui`.

Il modifie le backend, le frontend Market, le `Makefile` et la documentation. Il ne touche pas aux données P2 existantes avant exécution de la migration `0005_indicators_events`.

## 1. Copier les fichiers

Extraire le contenu du ZIP à la racine du projet :

```text
E:\Projet-dev\btc_analytics_bootstrap
```

Accepter le remplacement des fichiers existants.

## 2. Migration et checks

```powershell
make backend-install
make migrate
make backend-check
make frontend-check
```

La migration attendue est :

```text
0004_candle_provenance -> 0005_indicators_events
```

## 3. Première validation analytique

Ne pas lancer tous les timeframes immédiatement. Valider d'abord `1d` :

```powershell
make analysis-build TIMEFRAME=1d
```

Le résultat doit indiquer un nombre de `indicator_snapshots` proche du nombre de bougies closes `1d`, ainsi qu'un nombre d'`events` supérieur à zéro.

Le rebuild P4.v1 est transactionnel et remplace uniquement les snapshots/events de la version `p4.v1` pour le timeframe demandé.

## 4. Vérifier l'API

Backend lancé :

```powershell
make backend-dev
```

Endpoints utiles :

```text
http://localhost:8000/api/v1/analysis/indicators/registry
http://localhost:8000/api/v1/analysis/events/registry
http://localhost:8000/api/v1/analysis/status?timeframe=1d
http://localhost:8000/api/v1/analysis/indicators?timeframe=1d&limit=20
http://localhost:8000/api/v1/analysis/events?timeframe=1d&limit=100
```

## 5. Vérifier le frontend

```powershell
make frontend-dev
```

Ouvrir `http://localhost:3000`.

Valider :

- EMA20 / EMA50 / EMA200 visibles ;
- toggles Bollinger et Donchian ;
- pane RSI ;
- pane MACD ;
- markers d'événements ;
- valeurs RSI, ADX, ATR%, volume ratio, MFI, CMF, BB width et distance EMA200 ;
- provenance des bougies conservée ;
- chargement historique précédent toujours fonctionnel.

## 6. Important — timeframes lourds

P4.v1 utilise un **rebuild déterministe complet** du timeframe. Il est adapté à la validation `1d`, `4h`, `1h` et aux premiers essais. Avant de lancer systématiquement plusieurs millions de bougies `1m`, mesurer le temps et la taille PostgreSQL puis introduire un checkpoint incrémental si nécessaire.

Ne pas exécuter `make analysis-build-all` par réflexe tant que ce benchmark local n'a pas été fait.

## 7. Git

Après validation locale :

```powershell
git add .
git commit -m "feat: add canonical indicators and technical events"
git tag p4-indicators-events
```
