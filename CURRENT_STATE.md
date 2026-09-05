# Current State

> Source de vérité opérationnelle pour toute personne ou IA qui reprend le projet.

## État global

- **Phase actuelle** : `P7C-B — ZigZag Frontend`.
- **Statut** : P7C-A validé et tagué ; P7C-B implémenté en overlay frontend et en attente de `frontend-check` local.
- **Dernier jalon validé** : `p7c-a-zigzag-backend` (`1e1da7d`).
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
- P7A Context Explorer Backend — tag `p7a-context-explorer-backend` (`3b0d7f7`).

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


## Garde-fous

- une définition est un contrat réutilisable, pas un résultat ;
- un run est une exécution immuable, pas une définition ;
- aucune information future n'entre dans la sélection d'un anchor ;
- aucun buy/sell/position/trade/PnL ;
- les figures P5 restent expérimentales ;
- P7A ne contient aucun fichier frontend.

## P7B — Context Explorer Frontend

Statut : **fonctionnellement validé ; patch P7B.1 chart-first en attente de validation locale avant tag**.

Ajouts frontend :

- bibliothèque des définitions P7A ;
- historique des révisions ;
- chargement exact d'une révision dans P6B ;
- sauvegarde d'un run comme définition ;
- création d'une nouvelle révision depuis un run ;
- duplication, archivage et réactivation ;
- exécution d'une révision et résumé des outcomes ;
- navigateur des runs et comparaison 2–8 runs ;
- navigation d'une occurrence vers le chart ;
- filtre `all/native_only/synthetic_only` dans Forward Analysis ;
- interprétation explicite des plages `datetime-local` en UTC.

Aucun changement backend ni migration dans P7B.


### P7B.1 — UI chart-first

Refonte frontend uniquement demandée après smoke tests P7B :

- graphique permanent au centre sur desktop ;
- sidebar gauche pour marché / indicateurs / markers / patterns ;
- sidebar droite pour le builder Forward Analysis ;
- panneau inférieur pour Résultats / Occurrences / Bibliothèque-comparaison ;
- scroll indépendant par zone ;
- chart compact dans le workbench, sans changement de calcul ni d'API ;
- navigation occurrence → chart conservée.

Aucun changement backend ou migration.


## P7C-A — ZigZag Backend

Ajout d'un indicateur structurel ZigZag causal séparé des pivots P5.

Contrat canonique `p7c.v1` :

```text
ATR14 Wilder
reversal = 2.0 × ATR au pivot candidat
pivot_time != confirmed_at
closed candles only
```

Stockage : `zigzag_swings`, migration `0009_zigzag`.

API : `/api/v1/zigzag/registry`, `/status`, `/swings`.

Le lot P7C-A ne modifie ni les figures P5, ni les events, ni le Context Explorer.

Validation locale P7C-A : Ruff PASS, mypy PASS sur 86 sources, 49 tests PASS, build réel `1d` = 262 swings (131 highs / 131 lows). Tag : `p7c-a-zigzag-backend` (`1e1da7d`).

## P7C-B — ZigZag Frontend

Overlay frontend uniquement : ligne ZigZag TradingView, labels structurels HH/LH/HL/LL, pivots optionnels et inspecteur causal `pivot_time → confirmed_at` dans la sidebar gauche chart-first. Aucun calcul ZigZag n'est fait dans le navigateur et P5 reste inchangé.
