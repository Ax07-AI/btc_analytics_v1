# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P5B — Pattern UI`.
- **Statut** : moteur P5.v2 validé sur `1d` ; frontend P5B implémenté et à valider localement.
- **Dernier jalon validé** : `p4-indicators-events`.
- **Instrument canonique** : Binance Spot `BTCUSDC`.
- **Backend** : FastAPI + SQLAlchemy + Alembic.
- **Frontend** : Next.js + TypeScript + pnpm + shadcn/ui Base UI + TradingView Lightweight Charts™.
- **Base** : PostgreSQL local via Compose.
- **Stratégie / backtest / scanner / ML** : hors scope.

## Jalons validés

### P2 — Market Data

- backfill/sync Binance ;
- idempotence ;
- continuité historique BTCUSDC ;
- provenance `native` / `synthetic_proxy` ;
- tag `p2-market-data`.

### P3 — Market UI

- chandeliers/volume BTCUSDC ;
- TradingView Lightweight Charts™ ;
- fenêtres historiques ;
- sélection timeframe ;
- inspection OHLC/provenance.

### P4 — Indicators & Events

- registry `p4.v1` ;
- indicateurs canoniques ;
- events techniques descriptifs ;
- markers contextuels ;
- UI complète des indicateurs ;
- tag `p4-indicators-events`.

## Audit P5.v1

La validation visuelle a montré deux problèmes majeurs :

1. trop de figures géométriques proches/chevauchantes ;
2. rendu TradingView illisible lorsque beaucoup de patterns sont activés.

L'audit du moteur P5.v1 a identifié :

- seuils fixes en pourcentage peu adaptés au multi-timeframe ;
- absence de tendance préalable pour les figures de retournement ;
- classification des trendlines trop dépendante de la pente seule ;
- absence de contrôle de résidu/fit ;
- breakout et invalidation trop permissifs ;
- timeout fixe ;
- doublons géométriques successifs.

## P5A — Méthodologie et backend P5.v2

Implémenté :

- registry `p5.v2` ;
- pivots causaux `3/3` filtrés par prominence locale normalisée ATR ;
- tendance préalable pour Double Top/Bottom et H&S/IHS ;
- tolérances géométriques normalisées ATR ;
- contrôle d'erreur des trendlines ;
- largeur minimale des structures ;
- contraction obligatoire pour triangles/wedges ;
- stabilité de largeur pour channels/ranges ;
- validation de l'apex des structures convergentes ;
- confirmation par clôture + buffer ATR ;
- `breakout_strength_atr` et `volume_ratio_20` conservés comme evidence ;
- invalidation par réintégration de la structure ;
- lookahead et fenêtre d'invalidation proportionnels à la durée de formation ;
- `quality_score` géométrique 0..100 disponible dans `metadata` ;
- déduplication causale des nouveaux candidats proches ;
- outlines explicites pour Double Top/Bottom et H&S ;
- aucune migration DB supplémentaire : P5.v2 cohabite avec P5.v1 via `registry_version`.

Méthodologie canonique :

`docs/CHART_PATTERN_METHODOLOGY.md`

## Validation P5A locale

Validé sur `BTCUSDC 1d` :

```text
backend-check : 34 tests, Ruff/mypy verts
registry_version : p5.v2
pivots : 559
patterns : 143
transitions : 341
confirmed : 50
failed : 38
invalidated : 55
forming : 0
```

La validation quantitative ne remplace pas l'inspection visuelle des figures.

## P5B — Pattern UI

Implémenté côté frontend :

- `confirmed` uniquement par défaut ;
- seuil `quality_score >= 70` ajustable ;
- maximum 6 overlays hors focus ;
- liste filtrée plafonnée à 24 figures ;
- sélection d'une figure -> focus sur une seule géométrie ;
- zoom automatique autour de `start_time` / `end_time` ;
- pivots constitutifs affichés automatiquement en focus ;
- markers `confirmed` uniquement hors focus ;
- toutes les transitions de la figure sélectionnée disponibles en focus ;
- détail qualité / tendance préalable / breakout / métriques P5.v2 ;
- styles distincts par état ;
- aucune modification du moteur backend depuis le frontend.

Contrat UI canonique :

`docs/CHART_PATTERN_UI.md`

## Validation P5B requise

```text
make frontend-check
```

Puis validation visuelle sur `1d`, `4h`, `1h` avant le tag `p5-chart-patterns`.

## Interdictions de scope

Ne pas introduire stratégie, backtest, scanner, position, trade, PnL, ML ou signal d'achat/vente.
