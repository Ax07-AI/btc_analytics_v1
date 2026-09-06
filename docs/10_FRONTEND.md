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

## P7B — Context Explorer

P7B ajoute un panneau `ContextExplorerPanel` sous le Forward Analysis P6B.

Fonctions principales :

- bibliothèque des définitions sauvegardées filtrée par timeframe et état ;
- navigation entre révisions immuables ;
- chargement d'une révision exacte dans le builder P6B ;
- retour explicite vers un nouveau brouillon ;
- exécution d'une révision sauvegardée ;
- duplication et archivage/réactivation ;
- navigateur des runs persistés ;
- création d'une définition depuis un run réellement exécuté ;
- création d'une nouvelle révision depuis un run réellement exécuté ;
- comparaison descriptive de 2 à 8 runs sur leurs horizons communs ;
- affichage des warnings de comparabilité émis par le backend ;
- navigation d'une occurrence vers le chart, avec rechargement d'une fenêtre centrée autour de l'anchor.

Le builder P6B expose aussi le filtre de provenance P7A :

- `all` ;
- `native_only` ;
- `synthetic_only`.

Le rechargement d'une révision conserve le type de requête, la définition, les horizons, les seuils first-hit, la plage temporelle et le filtre de provenance. Les champs `datetime-local` sont interprétés en UTC, conformément au modèle canonique du projet.

La comparaison reste strictement descriptive : elle ne produit ni score, ni ranking, ni recommandation.

## P7B.1 — Workbench chart-first

Après validation fonctionnelle de P7B, l'interface est réorganisée autour d'un principe : **le graphique est la surface principale et reste visible pendant l'exploration**.

### Desktop

Le workspace utilise quatre zones indépendantes :

```text
┌──────────────┬──────────────────────────────┬──────────────────┐
│ Exploration  │                              │ Contrôle analyse │
│ gauche       │      Chart permanent         │ droite           │
│              │                              │                  │
│              ├──────────────────────────────┤                  │
│              │ Résultats / Occurrences /    │                  │
│              │ Bibliothèque-comparaison     │                  │
└──────────────┴──────────────────────────────┴──────────────────┘
```

- sidebar gauche : marché, indicateurs, markers, figures et accès Context Explorer ;
- centre haut : chart TradingView et barre OHLC/contrôles rapides ;
- sidebar droite : builder Forward Analysis contexte/séquence et paramètres forward ;
- centre bas : résultats, occurrences, bibliothèque/révisions/runs/comparaison.

Chaque sidebar et le panneau inférieur ont leur propre scroll. Les formulaires longs n'allongent donc plus la page au point de faire disparaître le chart.

### Forward Analysis

`ForwardAnalysisPanel` accepte un mode `sidebar`. L'état du builder reste unique. Après exécution, la réponse est remontée au workspace et rendue par `ForwardAnalysisResultsPanel` dans le panneau inférieur. Résumé et occurrences sont deux vues différentes du **même résultat**, sans recalcul côté frontend.

### TradingView

`TradingViewChart` accepte un mode `compact` destiné au workbench. Il réduit seulement la hauteur de présentation des panes ; la donnée, les séries, markers, patterns et règles de focus restent identiques.

### Context Explorer

Le Context Explorer est placé dans le panneau inférieur afin que la bibliothèque, les révisions, les runs et les comparaisons puissent être parcourus tout en gardant le graphique visible. `Voir` sur une occurrence continue de recharger une fenêtre historique autour de l'anchor et de centrer le chart.

### Responsive

Sous le breakpoint desktop, les mêmes zones se réempilent : chart d'abord, puis exploration, contrôle d'analyse et panneau inférieur. Aucun comportement analytique n'est supprimé.


## P7D — Workbench UX polish

P7D stabilise le workbench chart-first sans modifier les données ni les contrats API.

Sur desktop, les trois surfaces auxiliaires sont redimensionnables :

- largeur de la sidebar Exploration ;
- largeur du panneau de contrôle Forward Analysis ;
- hauteur du panneau inférieur.

Les dimensions sont bornées pour empêcher une zone de rendre le chart inutilisable. Chaque zone peut aussi être repliée indépendamment. Les préférences sont persistées localement sous la clé `btc-analytics:workbench-layout:v1` et ne contiennent aucune donnée analytique.

Raccourcis :

```text
Alt+1  replier/déployer Exploration
Alt+2  replier/déployer Analyse
Alt+3  replier/déployer le panneau inférieur
Alt+0  restaurer la disposition par défaut
```

Les raccourcis sont ignorés lorsqu'un champ de saisie, un select ou un élément éditable possède le focus.

Sous le breakpoint desktop, le layout empilé existant reste prioritaire ; les poignées de redimensionnement sont masquées.


## P8B — Pattern Calibration Frontend

P8B ajoute une inspection visuelle des diagnostics P8A dans le workbench chart-first existant. Le graphique reste la surface principale et aucun calcul de détection n'est déplacé vers le navigateur.

### Flux

```text
pattern_calibration_runs / pattern_candidate_diagnostics
                    ↓
       FastAPI /pattern-calibration/*
                    ↓
     pattern-calibration API adapter
                    ↓
       PatternCalibrationPanel
                    ↓ sélection
             MarketWorkspace
                    ↓
        TradingViewChart overlay
```

### Onglet Calibration

Le panneau inférieur P7D ajoute un onglet `Calibration` avec :

- snapshot/version P8A ;
- compteurs P5 et ZigZag ;
- résumé comparatif par `pattern_type` ;
- filtres `pivot_source`, accepted/rejected, famille et type ;
- navigateur de candidats ;
- inspecteur des points, métriques, flags et raisons de rejet.

Les taux d'acceptation sont descriptifs. L'UI ne classe jamais P5 ou ZigZag comme « meilleur ».

### Navigation candidat → chart

Sélectionner un candidat dans la liste ne modifie pas la fenêtre visible du chart : cela sélectionne uniquement le diagnostic et prépare son overlay. La navigation historique est une action explicite `Voir sur le chart`.

Lorsque cette action demande une période qui n'est pas déjà chargée, P8B charge une fenêtre autour de `start_time..end_time` et **fusionne** ces données avec celles déjà présentes au lieu de remplacer le chart courant. Le focus zoome ensuite avec marge sur la structure. Le candidat est rendu dans une couche dédiée :

- couleur selon la source de pivots ;
- trait plein si accepté, pointillé si rejeté ;
- points constitutifs marqués sur leur temps géométrique ;
- `confirmed_at` et `detected_at` restent affichés dans l'inspecteur.

Le polyline diagnostic relie uniquement les points fournis par P8A. Le frontend ne recalcule pas les trendlines, l'ATR, la classification géométrique ni les règles P5.v2.

### Déduplication P5

Pour un candidat `p5_pivots` accepté, `retained_in_p5_registry=false` est présenté comme « accepté · dédupliqué ». Cela distingue passage des règles et conservation finale dans le registry P5.

### Non-responsabilités

P8B ne modifie pas :

- `p5.v2` ;
- `p7c.v1` ;
- les patterns de production ;
- les seuils de calibration ;
- les outcomes P6/P7 ;
- le schéma PostgreSQL.
