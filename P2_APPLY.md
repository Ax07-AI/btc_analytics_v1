# Application du lot P2

Ce ZIP est conçu comme un **overlay** du dépôt local existant.

Il ne contient volontairement **aucun fichier `frontend/`**, afin de préserver l'initialisation shadcn/ui et les composants ajoutés localement.

## 1. Avant extraction

Depuis le projet actuel, conserver idéalement un commit Git ou une copie de sécurité.

## 2. Extraction

Extraire le contenu du ZIP à la racine de `btc_analytics_bootstrap` et accepter le remplacement des fichiers présents dans le lot.

Le dossier `frontend/` n'est ni remplacé ni supprimé.

## 3. Vérifier `.env`

Le fichier `.env.example` P2 contient notamment :

```text
BINANCE_BASE_URL=https://data-api.binance.vision
BINANCE_TIMEOUT_SECONDS=20
BINANCE_MAX_RETRIES=5
BTC_TIMEFRAMES=1m,5m,15m,1h,4h,1d
```

Si `.env` existe déjà, reporter ces valeurs si souhaité. Les valeurs absentes disposent de defaults backend.

## 4. Installer et migrer

```powershell
make db-up
make backend-install
make migrate
make backend-test
```

Puis :

```powershell
make backend-check
```

## 5. Premier test Binance

Ne pas démarrer par tous les timeframes. Valider d'abord le mécanisme sur `1d` :

```powershell
make market-backfill TIMEFRAME=1d
```

Démarrer le backend si nécessaire :

```powershell
make backend-dev
```

Puis vérifier :

```text
http://localhost:8000/api/v1/market/timeframes
http://localhost:8000/api/v1/market/candles?timeframe=1d&limit=20
http://localhost:8000/api/v1/market/gaps?timeframe=1d
```

## 6. Backfill des timeframes configurés

Après validation :

```powershell
make market-backfill-all
```

Maintenance ensuite :

```powershell
make market-sync-all
make market-repair TIMEFRAME=1h
```

## 7. Critère de passage à P3

P3 peut commencer quand :

- migration PostgreSQL OK ;
- tests backend OK ;
- backfill `1d` OK ;
- `/market/timeframes` montre une couverture cohérente ;
- `/market/candles` retourne des bougies `BTCUSDC` ordonnées ;
- `/market/gaps` fonctionne ;
- une relance du backfill n'ajoute pas de doublons.
