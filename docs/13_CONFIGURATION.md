# Configuration

## 1. Infrastructure

Variables principales :

- `APP_ENV`
- `LOG_LEVEL`
- `DATABASE_URL`
- `BACKEND_CORS_ORIGINS`

## 2. Market Data P2

- `BTC_SYMBOL=BTCUSDC` — canonique V1 ;
- `BINANCE_BASE_URL=https://data-api.binance.vision` ;
- `BINANCE_TIMEOUT_SECONDS=20` ;
- `BINANCE_MAX_RETRIES=5` ;
- `BTC_TIMEFRAMES=1m,5m,15m,1h,4h,1d`.

`BTC_TIMEFRAMES` est une liste séparée par virgules. Le backend valide chaque valeur contre les intervalles natifs Binance supportés.

## 3. Analytical definitions

Les paramètres d'indicateurs/events/patterns seront versionnés dans leurs couches respectives. Ils ne doivent pas être disséminés dans les routes ou composants UI.

## 4. Frontend

- package manager : pnpm ;
- UI : shadcn/ui ;
- chart : TradingView Lightweight Charts™ ;
- `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1` en développement.

## 5. Environnements

Au minimum : `development`, `test`. Le code ne dépend pas de chemins personnels.
