# Export des candles BTC

Ces fichiers contiennent l'intégralité des candles disponibles dans la base
`backend/data/scanner_crypto.sqlite3` pour le marché Binance spot `BTC/USDC`.

Les dates ci-dessous correspondent à `open_time`, en UTC (`Z`). La couverture
indiquée va de l'ouverture de la première bougie à l'ouverture de la dernière
bougie exportée ; elle ne garantit pas l'absence de trous dans l'échantillon.

| Timeframe | Fichier       |            Début |              Fin | Nombre de candles |
| --------- | ------------- | ---------------: | ---------------: | ----------------: |
| 1m        | `btc_1m.csv`  | 2026-07-21 01:30 | 2026-08-25 05:31 |            50 602 |
| 5m        | `btc_5m.csv`  | 2026-07-11 08:05 | 2026-08-27 20:55 |            13 722 |
| 15m       | `btc_15m.csv` | 2026-06-27 02:45 | 2026-08-17 15:30 |             4 954 |
| 30m       | `btc_30m.csv` | 2024-07-14 14:00 | 2026-08-27 20:00 |            37 646 |
| 1h        | `btc_1h.csv`  | 2024-06-01 00:00 | 2026-09-06 07:00 |            19 869 |
| 2h        | `btc_2h.csv`  | 2024-06-01 00:00 | 2026-09-06 06:00 |             9 935 |
| 4h        | `btc_4h.csv`  | 2018-12-15 00:00 | 2026-09-06 20:00 |            16 938 |
| 1d        | `btc_1d.csv`  | 2018-12-15 00:00 | 2026-09-06 00:00 |             2 823 |
| 3d        | `btc_3d.csv`  | 2018-12-15 00:00 | 2026-09-04 00:00 |               941 |
| 1w        | `btc_1w.csv`  | 2018-12-10 00:00 | 2026-08-31 00:00 |               404 |

Total exporté : **157 834 candles**.

## Rupture de couverture vérifiée

Une rupture importante a bien été confirmée avant réparation en comparant les
`open_time` successifs avec l'intervalle attendu de chaque timeframe. Le tableau
ci-dessous rappelle les slots initialement absents pour les timeframes dont les
échantillons couvrent cette période :

| Timeframe | Dernière bougie avant la rupture | Première bougie après la rupture | Durée de l'intervalle | Candles attendues absentes |
| --------- | -------------------------------- | -------------------------------- | --------------------: | -------------------------: |
| 4h        | 2022-09-29 00:00 UTC             | 2023-03-12 04:00 UTC             |             164 j 4 h |                        984 |
| 1d        | 2022-09-29 00:00 UTC             | 2023-03-12 00:00 UTC             |                 164 j |                        163 |
| 3d        | 2022-09-28 00:00 UTC             | 2023-03-12 00:00 UTC             |                 165 j |                         54 |
| 1w        | 2022-09-26 00:00 UTC             | 2023-03-06 00:00 UTC             |                 161 j |                         22 |

Les timeframes `1m`, `5m`, `15m`, `30m`, `1h` et `2h` commencent après cette
période dans l'export actuel ; leur absence de données sur cette fenêtre ne
constitue donc pas une rupture mesurable dans ces fichiers.

## Completer les periodes manquantes

Le script `scripts/fill_csv_gaps.py` reprend les regles d'integrite du backend :

```powershell
python scripts/fill_csv_gaps.py --all
python scripts/fill_csv_gaps.py --timeframe 4h --apply
```

Sans `--apply`, le script affiche uniquement le diagnostic et telecharge les
archives necessaires. Avec `--apply`, il ajoute les bougies disponibles dans
l'ordre chronologique, sans interpolation de prix, et peut etre relance sans
doublons. Les timeframes `3d` et `1w` peuvent etre agreges depuis les bougies
`1d` BTCBUSD ; les trous `4h` restants peuvent etre agreges depuis Coinbase
BTC-USD `1h`. `--strict` permet de refuser toute ecriture si un slot reste
indisponible.

Les trous recuperes directement sont pris dans les archives Binance. La
rupture structurelle 2022-09 -> 2023-03 est recuperee depuis `BTCBUSD`; les
gaps `4h` indisponibles chez Binance utilisent Coinbase `BTC-USD`. Toutes ces
lignes portent `provenance=synthetic_proxy`, leur `source_symbol` et une note
de construction. Les colonnes de provenance sont ajoutees aux exports qui ne
les possedent pas encore ; les lignes historiques existantes sont considerees
comme natives par defaut.

### Etat apres remplissage du 2026-09-06

Le remplissage a ajoute 1 228 lignes : 163 en `1d`, 22 en `1w`, 54 en `3d`
et 989 en `4h`. Le controle final ne trouve plus de gap dans ces quatre
timeframes. Les lignes non natives restent marquees `synthetic_proxy` avec
leur source et leur methode de construction.

Pour mettre a jour la base puis les CSV d'un timeframe :

```powershell
make market-sync-csv TIMEFRAME=4h
```

Pour tous les timeframes :

```powershell
make market-sync-csv-all
```
