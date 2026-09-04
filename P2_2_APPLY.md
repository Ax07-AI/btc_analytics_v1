# P2.2 — Application du patch de continuité BTCUSDC

Ce ZIP est un **overlay** à extraire à la racine du dépôt existant. Il supersède le patch P2.1 : si P2.1 n'a pas encore été appliqué, ce n'est pas un problème.

## 1. Sauvegarde Git

Vérifier d'abord :

```powershell
git status
```

Le working tree devrait idéalement être propre avant application.

## 2. Copier le patch

Copier le contenu du dossier `btc_analytics_p2_2_continuity` dans :

```text
E:\Projet-dev\btc_analytics_bootstrap
```

Accepter le remplacement des fichiers. Aucun fichier frontend n'est inclus.

## 3. Installer / migrer / vérifier

Depuis la racine :

```powershell
make backend-install
make migrate
make backend-check
```

## 4. Remplir d'abord le timeframe 1d

```powershell
make market-fill-continuity TIMEFRAME=1d
```

Attendu après succès :

```text
gap_count = 0
structural_gap_count = 0
unexpected_gap_count = 0
synthetic_candle_count = 163
```

La commande est idempotente : une deuxième exécution doit insérer `0` nouvelle bougie.

## 5. Contrôles API

Avec `make backend-dev` dans un autre terminal :

```text
GET http://localhost:8000/api/v1/market/timeframes
GET http://localhost:8000/api/v1/market/gaps?timeframe=1d
GET http://localhost:8000/api/v1/market/candles?timeframe=1d&provenance=synthetic_proxy&limit=500
GET http://localhost:8000/api/v1/market/candles?timeframe=1d&from=2022-09-28T00:00:00Z&to=2023-03-13T00:00:00Z&limit=500
```

Le endpoint gaps doit retourner `[]` pour `1d` après remplissage complet.

## 6. Étendre aux timeframes configurés

Une fois `1d` validé :

```powershell
make market-fill-continuity-all
```

Cette commande lit les archives mensuelles officielles Binance Data Vision du proxy `BTCBUSD`, vérifie les `.CHECKSUM`, puis remplit uniquement les slots structurellement absents.

## 7. Provenance

Une bougie proxy est stockée avec :

```text
source = binance_spot
symbol = BTCUSDC
provenance = synthetic_proxy
source_symbol = BTCBUSD
```

Une bougie native BTCUSDC ne peut jamais être écrasée par une bougie synthétique.

Important : les champs volume/trades des bougies synthétiques proviennent du marché BTCBUSD. Ils ne représentent pas une activité native BTCUSDC.

## 8. Git après validation

Après validation locale complète :

```powershell
git add .
git commit -m "feat: add BTCUSDC continuity reconstruction"
```

Ne créer le tag `p2-market-data` qu'après validation des timeframes souhaités.
