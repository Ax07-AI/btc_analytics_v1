# Market Data

## 1. Source canonique P2

- fournisseur : **Binance Spot** ;
- symbole : `BTCUSDC` ;
- endpoint public par défaut : `https://data-api.binance.vision` ;
- ressource : `GET /api/v3/klines` ;
- timezone de kline explicitement fixée à UTC (`timeZone=0`) ;
- aucune clé API nécessaire pour les endpoints publics utilisés.

La provenance persistée est `binance_spot`.

## 2. Timeframes

Le backend supporte les intervalles natifs Binance :

`1s, 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1M`.

La liste activée est configurée avec `BTC_TIMEFRAMES`. Valeur par défaut P2 :

```text
1m,5m,15m,1h,4h,1d
```

Chaque timeframe est récupéré directement depuis Binance. Aucun timeframe canonique n'est construit par resampling.

## 3. Mapping d'une kline

Champs conservés :

- open time ;
- OHLC ;
- volume base ;
- close time ;
- volume quote ;
- nombre de trades ;
- taker buy base volume ;
- taker buy quote volume ;
- état `is_closed` calculé par rapport à l'heure serveur Binance.

Le champ Binance inutilisé est ignoré.

Les valeurs décimales ne transitent jamais par `float` pendant l'ingestion.

## 4. Backfill complet

Commande :

```bash
make market-backfill TIMEFRAME=1h
```

ou tous les timeframes configurés :

```bash
make market-backfill-all
```

Algorithme :

1. valider l'existence de `BTCUSDC` via `exchangeInfo` ;
2. récupérer l'heure serveur Binance ;
3. reprendre au curseur de backfill si une exécution précédente a été interrompue ;
4. sinon commencer à `startTime=0` pour obtenir la première période disponible ;
5. demander jusqu'à 1000 klines par page ;
6. normaliser et upsert la page ;
7. commiter la page et son curseur ;
8. poursuivre jusqu'au présent ;
9. calculer couverture et gaps.

Le backfill est donc reprenable. Une relance après complétion se comporte comme une synchronisation incrémentale.

## 5. Synchronisation incrémentale

```bash
make market-sync TIMEFRAME=1h
make market-sync-all
```

La synchronisation repart de la dernière `open_time` connue, volontairement inclusive, afin de mettre à jour une éventuelle bougie encore ouverte. L'upsert empêche les doublons.

## 6. Repair des gaps

```bash
make market-repair TIMEFRAME=1h
make market-repair-all
```

Le système :

1. inspecte les `open_time` persistées ;
2. calcule les slots attendus selon le timeframe ;
3. identifie les plages manquantes ;
4. redemande uniquement ces plages à Binance ;
5. recalcule la couverture.

Un gap que Binance ne peut pas fournir reste un gap. Aucune interpolation n'est autorisée.

## 7. Bougie ouverte

Une kline renvoyée dont `close_time` est encore dans le futur par rapport à l'heure serveur est stockée avec `is_closed=false`.

Règle pour les phases suivantes :

- affichage possible ;
- aucun event confirmé persistant ;
- aucun pattern confirmé sur la base d'une clôture non survenue.

## 8. Idempotence

Contrainte DB :

```text
(source, symbol, timeframe, open_time)
```

Un upsert peut :

- insérer une bougie absente ;
- laisser intacte une bougie identique ;
- corriger les champs d'une bougie existante si Binance renvoie des valeurs différentes.

Il ne peut pas créer une seconde bougie avec la même identité.

## 9. Intégrité

Pour chaque timeframe, P2 suit :

- première bougie ;
- dernière bougie ;
- dernière bougie close ;
- nombre total de bougies ;
- nombre de bougies closes ;
- nombre de slots de bougies manquants ;
- état de complétion du backfill ;
- dernier sync ;
- dernier contrôle d'intégrité.

Les règles OHLC de source ne sont pas modifiées ou « réparées » localement.

## 10. API P2

- `GET /api/v1/market/timeframes`
- `GET /api/v1/market/candles`
- `GET /api/v1/market/gaps`
- `POST /api/v1/market/sync`

Les longues opérations historiques sont préférablement lancées via CLI.

## 11. Limites et charge

L'API Binance limite une requête kline à 1000 éléments. Le client P2 respecte cette limite et traite les réponses de rate limit/server error par retry/backoff.

L'API destinée au frontend limite une réponse candles à 5000 éléments ; P3 ajoutera la stratégie de chargement progressif du chart.

## 12. Continuité synthétique du trou BTCUSDC

Binance a supprimé les paires USDC fin septembre 2022, puis a réintroduit BTCUSDC en mars 2023. Le dataset natif BTCUSDC contient donc une interruption structurelle. P2.2 permet de produire une série de continuité sans masquer cette origine.

Commande :

```bash
make market-fill-continuity TIMEFRAME=1d
make market-fill-continuity-all
```

Règles :

- seules les plages classées `structural` peuvent être remplies ;
- la source proxy est `BTCBUSD` pendant cette fenêtre ;
- les données sont lues depuis les archives officielles Binance Data Vision ;
- chaque archive ZIP est vérifiée par son fichier `.CHECKSUM` SHA-256 ;
- chaque bougie reconstruite garde `source=binance_spot`, `symbol=BTCUSDC`, mais porte `provenance=synthetic_proxy` et `source_symbol=BTCBUSD` ;
- une bougie native a toujours priorité sur une bougie synthétique ;
- l'API peut filtrer `provenance=native` ou `provenance=synthetic_proxy`.

Attention : le proxy reprend également les volumes, quote volumes et nombres de trades du marché BTCBUSD. Ces champs décrivent donc l'activité du marché proxy, pas une activité hypothétique BTCUSDC. Les futures analyses utilisant le volume devront décider explicitement si elles acceptent ou excluent ces bougies.
