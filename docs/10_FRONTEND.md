# Frontend

## Stack canonique

- Next.js + TypeScript ;
- pnpm uniquement ;
- shadcn/ui Base UI pour l'interface ;
- TradingView Lightweight Charts™ pour le graphique marché.

Le frontend ne contacte jamais Binance directement. FastAPI est la seule source de données marché de l'interface.

## P3 — Market UI

### Flux

```text
PostgreSQL
   ↓
FastAPI /api/v1/market/*
   ↓
frontend market API adapter
   ↓
MarketWorkspace
   ↓
TradingViewChart
```

### Responsabilités

`src/lib/market/api.ts`

- transport HTTP ;
- sérialisation des query params ;
- erreurs API.

`src/lib/market/types.ts`

- contrats TypeScript correspondant aux réponses P2/P2.2.

`src/components/market/MarketWorkspace.tsx`

- sélection timeframe ;
- états loading/error/empty ;
- chargement initial et progressif ;
- résumé de couverture ;
- inspection OHLC/provenance.

`src/components/market/TradingViewChart.tsx`

- création/destruction du chart ;
- série candlestick ;
- série volume ;
- crosshair ;
- aucune requête HTTP ;
- aucune logique métier analytique.

## Fenêtres de données

Le navigateur ne doit pas demander tout l'historique `1m` en une seule fois.

P3 utilise :

- 1200 bougies pour la fenêtre initiale ;
- des lots précédents de 1200 bougies à la demande ;
- `last_closed_open_time` de `/market/timeframes` pour ancrer la fenêtre la plus récente.

Le backend conserve l'historique complet ; le frontend n'en matérialise qu'une fenêtre utile.

## Provenance

Le graphique peut mélanger les bougies `native` et `synthetic_proxy` afin de préserver la continuité de prix, mais l'interface doit toujours pouvoir montrer la provenance de la bougie inspectée.

P3 n'altère pas visuellement les chandeliers proxy : la provenance est présentée dans l'inspecteur et les compteurs. Une future décision UI pourra ajouter une zone/annotation spécifique sans changer le contrat métier.

## Timeframes

La liste affichée provient de `/market/timeframes`. Un timeframe configuré mais non backfillé reste visible avec l'état `vide`.

## TradingView

TradingView Lightweight Charts™ reste un adaptateur de visualisation. Les concepts `marker`, `indicator` et `pattern` n'appartiennent pas au composant chart et seront ajoutés dans des couches dédiées lors des phases suivantes.

## Validation P3

```text
pnpm lint
pnpm typecheck
pnpm build
```

Puis validation visuelle sur `http://localhost:3000` avec FastAPI démarré.


## P4 — couche analytique du chart

La page Market charge candles, indicator snapshots et events pour la même fenêtre temporelle. Elle propose des toggles pour EMA20/50/200, Bollinger, Donchian, RSI, MACD et markers. RSI et MACD utilisent les panes natives Lightweight Charts 5.2 ; les events utilisent `createSeriesMarkers`.

Le frontend ne calcule ni EMA, ni RSI, ni règle d'event. Il ne fait que projeter les contrats FastAPI.

## P5 — figures chartistes

Le workspace affiche les patterns P5.v2 issus de FastAPI. Les overlays sont filtrés par statut et qualité, les pivots globaux sont masqués par défaut, et un mode focus permet d'inspecter une figure avec ses points, segments et métriques. Le frontend ne détecte aucun pattern.

## P6B — Forward Analysis Explorer

### Flux

```text
registries P4/P5 déjà chargés par MarketWorkspace
                ↓
       ForwardAnalysisPanel
                ↓
 POST /api/v1/analysis/forward
                ↓
 statistiques + occurrences + censure + provenance
```

`ForwardAnalysisPanel` est remonté avec `key={timeframe}`. Un changement de timeframe remet donc à zéro le formulaire et les résultats P6B, ce qui évite d'afficher un run d'un timeframe précédent comme s'il appartenait au nouveau.

### Builder de contexte

L'UI peut définir :

- anchor event ;
- anchor transition de pattern ;
- condition indicateur au temps T ;
- event dans les N bougies précédentes ;
- transition de pattern dans les N bougies précédentes ;
- qualité minimale P5.v2 pour une condition pattern.

Les valeurs proposées viennent des registries déjà chargés par le parent. Aucun nom d'indicateur, event ou pattern n'est recalculé dans le navigateur.

### Builder de séquence

Une séquence contient au moins deux étapes. Chaque étape après la première expose `within_bars`. La dernière étape est l'anchor final ; des conditions finales peuvent ensuite être appliquées au même mécanisme que le builder de contexte.

### Paramètres forward

- horizons : entiers entre 1 et 2000 bougies ;
- maximum d'occurrences : 1..5000 ;
- first-hit haut/bas : pourcentages positifs <= 100 ;
- plage temporelle optionnelle convertie en ISO UTC ;
- persistance du résumé de run optionnelle.

### Présentation des résultats

Pour l'horizon sélectionné :

- occurrences complètes / total ;
- moyenne et médiane ;
- P25/P75 ;
- excursions moyenne haute/basse ;
- positifs / négatifs ;
- first-hit haut/bas/ambigu/aucun ;
- censure ;
- provenance proxy ;
- détail occurrence par occurrence.

Le terme **excursion basse** est volontaire. `max_downside_pct` peut être positif si tous les lows futurs restent au-dessus du close de référence ; afficher « baisse maximale +x % » serait trompeur.

### Petits échantillons

L'interface affiche un avertissement :

- `n < 30` : échantillon faible, lecture descriptive uniquement ;
- `30 <= n < 100` : échantillon limité, prudence sur les moyennes et taux.

Il ne s'agit pas d'un test de significativité statistique et aucune conclusion de trading n'est produite.

### Non-responsabilités

P6B ne calcule pas :

- indicateurs ;
- events ;
- patterns ;
- anchors ;
- rendements futurs ;
- MFE/MAE ;
- first-hit.

Tous ces éléments viennent du backend P6A/P4/P5. Le frontend ne fait que construire la requête et présenter la réponse.
