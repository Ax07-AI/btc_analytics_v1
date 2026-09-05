# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P6B — Forward Analysis Frontend`.
- **Statut** : implémenté dans le lot P6B ; validation locale utilisateur requise avant commit/tag.
- **Dernier jalon validé** : `p6a-forward-analysis-backend` (`43e1b79`).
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
- P6A Forward Analysis Backend — tag `p6a-forward-analysis-backend` (`43e1b79`).

## P6A — backend validé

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

Validation locale finale P6A : Ruff PASS, mypy PASS sur 70 sources, 40 tests PASS. Smoke tests réels validés sur contexte, persistance, censure, séquence et forward séquence.

## P6B — implémenté dans ce lot

### Forward Analysis Explorer

Nouveau panneau sous le workspace marché :

- mode `Contexte` : anchor event/pattern + conditions indicateur/event/pattern ;
- mode `Séquence` : 2..10 étapes côté contrat, fenêtre `within_bars`, conditions finales ;
- plage temporelle optionnelle ;
- horizons configurables ;
- seuils first-hit haut/bas ;
- persistance du résumé du run optionnelle ;
- réutilisation des registries déjà chargés par `MarketWorkspace` ;
- aucun calcul technique dans le navigateur.

### Résultats

- `n` et garde-fou échantillon faible ;
- moyenne + médiane + P25/P75 ;
- excursions haute/basse ;
- first-hit haut/bas/ambigu/aucun ;
- nombre de séries censurées ;
- provenance `native` / `synthetic_proxy` ;
- tableau occurrence par occurrence pour l'horizon sélectionné ;
- run key visible si `persist_run=true`.

L'UI utilise le libellé **excursion basse** : la valeur peut être positive si le plus bas futur reste au-dessus du close de référence.

## Validation P6B

```text
make frontend-check
```

Puis smoke tests `1d` documentés dans `P6B_APPLY.md` :

```text
Contexte EMA20/50↑ + RSI14 50..60 : n attendu = 5
Séquence RSI50↑ → EMA20/50↑ <=20 bars : n attendu = 22
H20 séquence : 21 complètes / 22, dernier anchor censuré
```

## Garde-fous

- un anchor est résolu avant toute lecture du futur ;
- un outcome futur ne peut jamais modifier son propre échantillon ;
- aucune notion buy/sell/position/trade/PnL ;
- les figures P5 restent expérimentales et filtrables par qualité ;
- P6B ne contient aucun fichier backend ni migration.
