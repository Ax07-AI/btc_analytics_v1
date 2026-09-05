# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P7A — Context Explorer Backend`.
- **Statut** : implémenté dans le lot P7A ; validation locale utilisateur requise avant commit/tag.
- **Dernier jalon validé** : `p6b-forward-analysis-frontend` (`e14d74c`).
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
- P5 Chart Patterns — tag `p5-chart-patterns`; moteur P5.v2 utilisable mais expérimental et à recalibrer plus tard.
- P6A Forward Analysis Backend — tag `p6a-forward-analysis-backend` (`43e1b79`).
- P6B Forward Analysis Frontend — tag `p6b-forward-analysis-frontend` (`e14d74c`).

## P6 — analytique validée

### Context / Sequence

- context resolver `p6.v1` ;
- sequence resolver `p6.v1` ;
- anchors figés avant toute lecture future ;
- technical events + pattern transitions + conditions indicateurs/events/patterns.

### Forward Analysis

- horizons multi-bougies ;
- forward return ;
- excursions haute/basse ;
- temps vers les extrêmes ;
- first-hit et `ambiguous_same_candle` ;
- censure `end_of_series` ;
- détection `data_gap` ;
- `future_contains_synthetic` ;
- agrégats moyenne/médiane/P25/P75 ;
- `analysis_runs` persistés.

Validation locale P6A : Ruff PASS, mypy PASS sur 70 sources, 40 tests PASS, smoke tests réels contexte/séquence/censure/persistance PASS.

### P6B

Le frontend expose un builder contexte/séquence et les résultats forward. Smoke tests réels validés :

```text
Contexte EMA20/50↑ + RSI14 50..60 : n = 5
Séquence RSI50↑ → EMA20/50↑ <=20 bars : n = 22
H20 séquence : 21 complètes / 22, dernier anchor censuré
```

## P7A — Context Explorer Backend

### Définitions sauvegardées

P7A introduit `analysis_definitions` et `analysis_definition_revisions`.

Une définition sauvegardée contient :

- nom / description ;
- timeframe ;
- contexte OU séquence ;
- horizons ;
- seuils first-hit ;
- filtre de provenance d'anchor ;
- versions des registries au moment de la révision.

Toute modification crée une nouvelle révision immuable. `expected_revision` protège contre les écrasements concurrents.

### Duplication / archivage

- duplication depuis une révision courante ou historique ;
- filiation `parent_definition_key` + `parent_revision` ;
- archivage réversible ;
- aucune suppression destructive en P7A ;
- une définition archivée ne peut pas être révisée tant qu'elle reste archivée.

### Provenance

Le filtre P7A v1 porte sur la provenance de l'anchor :

```text
all
native_only
synthetic_only
```

Il est appliqué après résolution causale des anchors et avant calcul forward. `future_contains_synthetic` reste une mesure P6 distincte et n'est pas requalifiée en censure.

### Runs et comparaison

Un run exécuté depuis une définition stocke :

```text
saved_definition_key
saved_definition_revision
anchor_provenance_filter
```

P7A ajoute aussi :

- listing paginé des runs ;
- comparaison de 2..8 runs ;
- intersection des horizons ;
- alignement des statistiques descriptives ;
- warnings si timeframe, query kind, versions moteur/registries ou provenance diffèrent.

Aucun classement de « meilleur contexte » n'est produit.

### Routes P7A

```text
POST /api/v1/analysis/definitions
GET  /api/v1/analysis/definitions
GET  /api/v1/analysis/definitions/{definition_key}
PUT  /api/v1/analysis/definitions/{definition_key}
GET  /api/v1/analysis/definitions/{definition_key}/revisions
POST /api/v1/analysis/definitions/{definition_key}/duplicate
POST /api/v1/analysis/definitions/{definition_key}/archive
POST /api/v1/analysis/definitions/{definition_key}/run
GET  /api/v1/analysis/runs
POST /api/v1/analysis/compare-runs
```

Migration : `0008_context_explorer`.

Validation du lot reconstruit : 45 tests PASS, compileall PASS, migration `0001→0008→0007→0008` PASS. Ruff/mypy restent à valider dans l'environnement local utilisateur.

## Prochaine étape après validation P7A

`P7B — Context Explorer Frontend`, lot frontend séparé : bibliothèque de définitions, historique des révisions, duplication, archivage, lancement d'une révision et comparaison visuelle des runs.

## Garde-fous

- une définition est un contrat réutilisable, pas un résultat ;
- un run est une exécution immuable, pas une définition ;
- aucune information future n'entre dans la sélection d'un anchor ;
- aucun buy/sell/position/trade/PnL ;
- les figures P5 restent expérimentales ;
- P7A ne contient aucun fichier frontend.
