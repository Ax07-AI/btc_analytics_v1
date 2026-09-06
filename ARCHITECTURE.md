# Architecture cible

## 1. Vue générale

```text
┌──────────────────────────────┐
│          Binance Spot        │
│         REST Klines          │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│      Market Data Ingestion   │
│ backfill / sync / validation │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│          PostgreSQL          │
│ candles + derived analytics  │
└──────┬────────┬────────┬─────┘
       │        │        │
       ▼        ▼        ▼
 Indicators   Events   Patterns
       │        │        │
       └────────┼────────┘
                ▼
       Context / Sequence Engine
                │
                ▼
        Forward Analysis Engine
                │
                ▼
┌──────────────────────────────┐
│            FastAPI           │
│ market / analysis / metadata │
└──────────────┬───────────────┘
               │ HTTP JSON
               ▼
┌──────────────────────────────┐
│      Next.js + TypeScript    │
│ chart / builder / statistics │
└──────────────────────────────┘
```

## 2. Architecture logique backend

Le backend est organisé en couches explicites.

### `market_data`

Responsabilités :

- parler à Binance ;
- normaliser les klines ;
- persister les bougies ;
- détecter gaps et doublons ;
- connaître la couverture par timeframe.

Cette couche ne calcule aucun indicateur.

Implémentation P2 :

- `BinanceMarketDataClient` : REST public Binance, retry/backoff ;
- `MarketDataService` : backfill, incremental, repair ;
- `MarketDataRepository` : persistence idempotente et couverture ;
- `integrity` : détection de slots manquants ;
- CLI locale pour les opérations longues ;
- routes FastAPI de lecture et synchronisation explicite.

### `indicators`

Responsabilités :

- définir les indicateurs et paramètres ;
- gérer le warm-up ;
- calculer les valeurs ;
- versionner la logique ;
- persister les valeurs.

Cette couche ne produit aucune décision de trading.

### `events`

Responsabilités :

- détecter une transition ponctuelle au timestamp T ;
- persister un événement idempotent ;
- conserver ses paramètres et son evidence ;
- exposer les événements au frontend.

### `patterns`

Responsabilités :

- dériver des pivots/structures ;
- identifier une instance de figure ;
- faire évoluer son état de façon causale ;
- conserver la géométrie utile au rendu ;
- historiser les transitions.

### `contexts`

Responsabilités :

- exprimer des filtres au temps T ;
- joindre événements, valeurs d'indicateurs et état des patterns ;
- résoudre toutes les occurrences historiques correspondantes.

### `sequences`

Responsabilités :

- exprimer plusieurs événements/conditions ordonnés ;
- imposer une fenêtre maximale entre les étapes ;
- choisir explicitement l'anchor final de la séquence.

### `forward_analysis`

Responsabilités :

- recevoir une liste d'anchors déjà déterminés ;
- observer uniquement les bougies futures ;
- calculer les outcomes ;
- agréger les résultats.

Cette couche ne peut pas modifier la sélection des anchors en fonction des résultats futurs.

### `pattern_calibration`

Responsabilités P8A :

- comparer les mêmes règles P5.v2 sur `p5_pivots` et `zigzag_p7c` ;
- enregistrer les fenêtres candidates acceptées et rejetées ;
- exposer les métriques ATR/géométriques et raisons de rejet ;
- distinguer passage des règles et déduplication P5 ;
- fournir un diagnostic reproductible au futur mode d'inspection P8B.

Cette couche est strictement diagnostique : elle ne modifie pas `chart_patterns`, ne change pas le registry P5 et ne consulte aucun outcome forward pour accepter/rejeter une figure.

### `explorer`

Responsabilités P7A :

- sauvegarder les définitions analytiques réutilisables ;
- versionner les définitions par révisions immuables ;
- dupliquer et archiver sans perdre l'historique ;
- exécuter une révision via le moteur P6 existant ;
- relier les runs persistés à la définition/révision source ;
- comparer descriptivement plusieurs runs sur leurs horizons communs.

`explorer` orchestre des contrats P6 mais ne recalcule ni indicateurs, ni événements, ni patterns, ni outcomes.

### `api`

Responsabilités :

- validation des entrées ;
- orchestration des use cases ;
- sérialisation ;
- pagination ;
- erreurs HTTP ;
- aucun calcul métier complexe dans les routes.

## 3. Frontend

Le frontend utilise **TradingView Lightweight Charts™** comme moteur de chart (ADR-0007), **pnpm** comme gestionnaire de paquets et **shadcn/ui** comme système de composants (ADR-0008). Les contrats métier/API restent indépendants de ces choix de présentation.

Répartition UI :

- shadcn/ui fournit les primitives d’interface, layouts, formulaires, filtres, tables, dialogs et panneaux ;
- TradingView Lightweight Charts™ est réservé au rendu du marché, des séries, markers et annotations ;
- aucune logique métier analytique canonique ne doit être déplacée dans des composants shadcn ou TradingView.

Le frontend comporte trois domaines principaux :

1. **Market** — chart, overlays, markers, figures.
2. **Explore** — construction de contextes et séquences.
3. **Analysis** — outcomes, statistiques, occurrences et navigation vers le chart.

Le frontend ne recalcule pas les indicateurs canoniques. Il affiche les valeurs produites par le backend.

### P3 — Flux Market UI

```text
GET /api/v1/market/timeframes
        ↓
choix d'un timeframe disponible
        ↓
GET /api/v1/market/candles (fenêtre bornée)
        ↓
MarketWorkspace
        ↓
TradingViewChart (candles + volume)
```

Le navigateur ne charge jamais l'intégralité de l'historique `1m` d'un coup. La fenêtre initiale contient au plus 1200 bougies et l'historique précédent est récupéré par lots. La provenance P2.2 (`native` / `synthetic_proxy`) reste visible dans l'inspecteur et n'est jamais supprimée au niveau frontend.

## 4. Base de données

PostgreSQL est retenu pour la V1 afin de conserver un système simple :

- une seule base canonique ;
- contraintes d'unicité ;
- transactions ;
- requêtes relationnelles adaptées aux contextes ;
- JSONB lorsque la structure varie ;
- indexation standard ;
- migrations faciles à tracer.

Aucune extension PostgreSQL spécifique n'est requise en P2. Une extension temporelle ne sera envisagée que si les mesures réelles de performance le justifient.

## 5. Synchronisation des calculs dérivés

Chaque donnée dérivée doit connaître :

- la version de sa définition ;
- ses paramètres ;
- le dernier timestamp calculé ;
- si un recalcul complet est nécessaire après changement de définition.

Priorité : simplicité et correction avant sophistication de scheduling.

## 6. Flux d'une nouvelle bougie close

```text
1. Binance → nouvelle bougie close
2. validation + upsert candle
3. calcul des indicateurs dépendants
4. détection des events
5. mise à jour des pattern instances
6. mise à disposition via API
```

L'analyse future n'est pas automatiquement nécessaire à chaque nouvelle bougie : elle peut être calculée à la demande à partir des anchors.

## 7. Causalité technique

Pour un timestamp T :

- candle[T] est autorisée si elle est close ;
- candle[T+1] est interdite aux indicateurs/events/patterns/contextes de T ;
- un pattern confirmé à T peut utiliser l'historique jusqu'à T ;
- un outcome à horizon H peut utiliser T+1 ... T+H ;
- les occurrences n'ayant pas H bougies futures sont marquées censurées/incomplètes pour cet horizon.

## 8. Idempotence

Les opérations suivantes doivent être rejouables sans créer de doublons :

- backfill de bougies ;
- sync incrémentale ;
- calcul d'indicateur pour une version donnée ;
- détection d'événement pour une version donnée ;
- transitions de pattern.

## 9. Ports/adapters

Les dépendances externes sont isolées derrière des interfaces logiques :

- fournisseur de market data ;
- stockage ;
- horloge si nécessaire ;
- moteur de calcul.

Cela n'implique pas une architecture excessivement abstraite : on crée une interface seulement lorsqu'elle protège un contrat utile.

## 10. Structure de dépôt

Cette arborescence est maintenant matérialisée. P2 implémente réellement `market_data`, les modèles DB associés, la migration `0002_market_data`, la CLI de synchronisation et les routes `/api/v1/market/*`.

```text
/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── market_data/
│   │   ├── indicators/
│   │   ├── events/
│   │   ├── patterns/
│   │   ├── contexts/
│   │   ├── sequences/
│   │   ├── forward_analysis/
│   │   ├── explorer/
│   │   └── persistence/
│   └── tests/
├── frontend/
│   └── src/
├── docs/
├── README.md
├── PROJECT.md
├── CURRENT_STATE.md
├── ROADMAP.md
└── AI_INSTRUCTIONS.md
```

## 11. Interdictions architecturales

- pas de module `strategy` ;
- pas de module `backtest` ;
- pas de module `scanner` ;
- pas de module `ml` ;
- pas de propriété `buy_signal` / `sell_signal` comme concept canonique ;
- pas de `position`, `entry`, `exit`, `pnl` dans le modèle analytique ;
- pas de calcul d'indicateur divergent entre frontend et backend.


## P2.2 — couche de continuité

```text
BTCUSDC native Binance ----------------------------┐
                                                  ├─> candles BTCUSDC résolues
BTCBUSD Data Vision --[structural gap only]------>│   provenance obligatoire
```

La continuité synthétique ne remplace jamais une bougie native. Elle sert uniquement à éviter une rupture analytique lorsque le marché BTCUSDC était indisponible sur Binance.


## P4 — Indicators & Events

P4 ajoute deux couches backend distinctes :

```text
candles closes
   ↓
IndicatorEngine (registry p4.v1)
   ↓
indicator_snapshots
   ↓
EventEngine (registry p4.v1)
   ↓
technical_events
   ↓
FastAPI /analysis/*
   ↓
TradingView overlays / panes / markers
```

Les calculs d'indicateurs sont streaming et causaux : l'algorithme parcourt les bougies closes dans l'ordre et garde uniquement les états/fenêtres nécessaires en mémoire. Le frontend ne recalcule aucun indicateur.

`indicator_snapshots` conserve un document de valeurs versionné par bougie. `technical_events` conserve les occurrences ponctuelles avec payload minimal et provenance. Une bougie `synthetic_proxy` peut alimenter la continuité analytique mais sa provenance reste propagée dans le snapshot et dans l'event.

P4.v1 utilise volontairement un rebuild complet par timeframe afin de privilégier la déterminisme avant optimisation. Les timeframes très lourds, notamment `1m`, doivent être benchmarkés avant généralisation ; un checkpoint incrémental exact sera ajouté si les mesures le justifient.

## P4.3 — Indicator UI registry-driven

P4.3 ne modifie pas le moteur analytique. Il expose davantage de séries P4.v1 dans le frontend en séparant explicitement deux sources de configuration :

```text
FastAPI registries
  ├─ label / family / description / event metadata
  └─ source canonique métier

frontend indicator-ui.ts
  ├─ couleur
  ├─ pane TradingView
  ├─ line vs histogram
  ├─ visibilité par défaut
  └─ dépendances visuelles des markers
```

Le frontend ne duplique donc pas les définitions métier des indicateurs. La seule configuration locale est celle nécessaire au rendu.

Les séries de prix (SMA, EMA, Bollinger, VWAP, Donchian, rolling levels) restent dans le pane principal. Les oscillateurs/mesures ont des panes créés à la demande. Le volume brut devient lui aussi un pane activable plutôt qu'un overlay obligatoire.

Lorsqu'une sélection change, `TradingViewChart` peut être reconstruit mais doit :

1. réinjecter immédiatement chandeliers, séries et markers ;
2. conserver la plage visible précédente ;
3. ne jamais demander un recalcul backend.

Les markers sont filtrés localement selon une table de dépendances visuelles. Exemple : un cross EMA20/50 n'est proposé que lorsque `ema_20` et `ema_50` sont visibles ; un event DMI requiert `plus_di_14` et `minus_di_14`.

## P5 — Chart Patterns (implémentation)

P5 matérialise la couche `patterns` annoncée dans l'architecture initiale.

```text
candles closes
   ↓
pivot detector 3/3
   ↓
price_pivots
   ↓
pattern engine p5.v1
   ↓
chart_patterns + pattern_transitions
   ↓
FastAPI /patterns/*
   ↓
TradingView overlays + transition markers + pivots
```

### Causalité des pivots

Un pivot appartient à `pivot_time` mais n'est disponible qu'à `confirmed_at`, trois bougies plus tard en P5.v1. Les patterns utilisent `confirmed_at` comme frontière d'information : leur transition `forming` ne peut pas précéder la confirmation du dernier pivot requis.

### Historisation d'état

`chart_patterns.status` décrit l'état final connu au moment du rebuild. `pattern_transitions` conserve la chronologie causale : `forming`, puis éventuellement `confirmed`, `failed` et/ou `invalidated`.

Cette séparation est nécessaire pour P6/P7 : une analyse historique doit pouvoir ancrer exactement la confirmation sans utiliser le statut final futur de la figure.

### Frontend

Le frontend ne redétecte aucune figure. Il reçoit `points`, `segments`, statut et transitions depuis FastAPI. Les segments sont dessinés par des `LineSeries` TradingView sur le pane prix. Les markers de patterns et l'affichage des pivots sont indépendants des markers techniques P4.

Pour éviter une explosion du nombre de séries TradingView, le rendu simultané est borné à 80 patterns correspondant aux filtres courants. Ce plafond est une contrainte de présentation, pas une suppression des patterns backend.

### Performance P5.v1

Le moteur charge actuellement les bougies closes du timeframe pour construire la structure globale. Cette solution privilégie correction et déterminisme pour la première version. Le passage `1m` doit être benchmarké avant usage massif ; P9 pourra introduire une détection incrémentale/checkpointée sans modifier les contrats P5.

## P6A — Context / Sequence / Forward Analysis

P6A matérialise les trois couches qui étaient jusqu'ici seulement prévues :

```text
Indicators / Events / Pattern transitions
                 ↓
        ContextResolver (p6.v1)
                 ├──────────────┐
                 ↓              ↓
            anchors      SequenceResolver
                 └───────┬──────┘
                         ↓
                anchors figés
                         ↓
             ForwardAnalysisEngine
                         ↓
        outcomes + statistiques descriptives
                         ↓
                   analysis_runs
```

Règle de dépendance : `forward_analysis` peut lire le futur mais ne peut jamais appeler une règle qui modifie la sélection des anchors selon cet outcome.

P6A est backend-only. Aucun calcul P6A canonique n'est ajouté au frontend avant P6B.

### Performance

La V1 privilégie la correction : le futur est lu par anchor sur un horizon borné. Les recherches massives `1m` doivent être benchmarkées avant ajout éventuel d'un mode batch SQL. Le contrat API doit rester stable si cette optimisation est introduite.


## P8B — Pattern Calibration UI

P8B ajoute une projection diagnostique sans nouvelle logique métier :

```text
FastAPI /pattern-calibration/*
          ↓
frontend/src/lib/pattern-calibration
          ↓
PatternCalibrationPanel (panneau inférieur P7D)
          ↓ sélection candidat
MarketWorkspace recharge la fenêtre historique
          ↓
TradingViewChart overlay diagnostic
```

Le candidat P8A reste distinct d'un `ChartPattern` P5 de production. `TradingViewChart` reçoit donc un `calibrationCandidate` séparé et ne le fusionne pas avec `patterns`. Les points sont projetés tels quels ; aucune trendline, métrique ATR ou décision d'acceptation n'est recalculée dans le navigateur.
