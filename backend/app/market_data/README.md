# market_data

Couche P2 implémentée pour Binance Spot `BTCUSDC`.

Modules :

- `binance.py` — client REST public + parsing Decimal + retry/backoff ;
- `timeframes.py` — intervalles Binance et calcul temporel ;
- `models.py` — ORM `candles` / `market_data_coverage` ;
- `repository.py` — upsert et requêtes DB ;
- `integrity.py` — gaps ;
- `service.py` — backfill/incremental/repair ;
- `schemas.py` — contrats API ;
- `cli.py` — opérations longues locales.

Cette couche ne calcule aucun indicateur et ne produit aucun signal de trading.
