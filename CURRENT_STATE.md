# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P6A — Forward Analysis Backend`.
- **Statut** : implémenté dans le lot P6A ; validation locale utilisateur requise avant P6B.
- **Dernier jalon validé** : `p5-chart-patterns` (`86b4ed5`).
- **Instrument canonique** : Binance Spot `BTCUSDC`.
- **Backend** : FastAPI + SQLAlchemy + Alembic.
- **Frontend** : Next.js + TypeScript + pnpm + shadcn/ui + TradingView Lightweight Charts™.
- **Base** : PostgreSQL local via Compose.
- **Stratégie / backtest / scanner / ML** : hors scope.

## Jalons validés

- P1 Bootstrap — tag `p1-bootstrap`.
- P2 Market Data — tag `p2-market-data`.
- P3 Market UI — validé fonctionnellement.
- P4 Indicators & Events — tag `p4-indicators-events`.
- P5 Chart Patterns — tag `p5-chart-patterns`; moteur P5.v2 utilisable mais encore expérimental et à recalibrer plus tard.

## P6A — implémenté dans ce lot

### Context resolver `p6.v1`

Anchors : technical event P4 ou pattern transition P5.

Conditions : valeur d'indicateur au temps T, event même bougie/récent, transition de pattern même bougie/récente, filtre `min_quality_score` P5.v2.

Route : `POST /api/v1/analysis/resolve`.

### Sequence resolver `p6.v1`

- 2..10 étapes ;
- events / pattern transitions ;
- fenêtre `within_bars` ;
- anchor = dernière étape ;
- conditions finales optionnelles ;
- politique déterministe : correspondance antérieure valide la plus proche.

Route : `POST /api/v1/analysis/resolve-sequence`.

### Forward engine `p6.v1`

Mesures : forward return, max upside/downside, temps vers les extrêmes, first-hit, `ambiguous_same_candle`, censure `end_of_series`, détection `data_gap`, provenance synthétique future.

Agrégations : moyenne, médiane, min/max, P25/P75, signes des returns, excursions, first-hit.

Routes :

```text
POST /api/v1/analysis/forward
GET  /api/v1/analysis/runs/{run_key}
```

### Stockage

Migration `0007_forward_analysis`, table `analysis_runs`.

Les runs stockent définition, versions, horizons, seuils, nombre d'anchors et résumé. Les matrices détaillées restent recalculables.

## Validation du lot P6A

```text
make backend-install
make migrate
make backend-check
```

Puis smoke test via Swagger sur `/analysis/resolve`, `/resolve-sequence`, `/forward`.

Commencer par `1d` avant toute analyse large sur `1m`.

## P6B — non commencé

Frontend séparé prévu après validation P6A : builder de contexte/séquence, horizons/first-hit, résultats/statistiques et navigation occurrence → chart.

## Garde-fous

- un anchor est résolu avant toute lecture du futur ;
- un outcome futur ne peut jamais modifier son propre échantillon ;
- aucune notion buy/sell/position/trade/PnL ;
- les figures P5 restent expérimentales et filtrables par qualité.
