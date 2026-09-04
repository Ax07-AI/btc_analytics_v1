# Projet — BTC Analytics

## 1. Objectif

Construire une application locale, simple et explicable, dédiée à l'analyse technique du BTC.

Le système doit conserver l'historique des bougies, calculer des indicateurs, détecter des événements et figures chartistes, permettre leur combinaison en contextes ou séquences, puis mesurer **ce qui s'est réellement produit ensuite sur le prix**.

La finalité n'est pas de décider quoi acheter ou vendre. La finalité est de répondre à des questions analytiques telles que :

> Après un croisement haussier EMA20/EMA50, lorsque le RSI se situait entre 50 et 60 et qu'un triangle haussier venait d'être confirmé, comment le prix s'est-il comporté dans les 1, 3, 6, 12 et 24 bougies suivantes ?

## 2. Chaîne fonctionnelle

```text
MARKET DATA
    ↓
INDICATORS
    ↓
EVENTS ──────────────┐
    ↓                 │
PATTERNS              │
    ↓                 │
CONTEXTS / SEQUENCES ◄┘
    ↓
FORWARD PRICE ANALYSIS
    ↓
API / VISUALISATION / STATISTICS
```

## 3. Périmètre V1

### Marché

- fournisseur : Binance Spot ;
- symbole principal et unique de la V1 : `BTCUSDC` ;
- plusieurs timeframes Binance ;
- bougies OHLCV historiques complètes disponibles ;
- synchronisation incrémentale des nouvelles bougies ;
- UTC comme référence temporelle.

### Analyse technique

- indicateurs techniques déterministes ;
- événements dérivés des indicateurs ou du prix ;
- figures chartistes détectées par des règles explicites ;
- marqueurs et overlays destinés à la visualisation ;
- contextes combinant plusieurs états observables au temps T ;
- séquences ordonnées d'événements ;
- mesures de trajectoire future du prix à partir d'un instant d'ancrage.

### Interface

- graphique chandelier ;
- sélection du timeframe et de la période ;
- overlays d'indicateurs ;
- markers d'événements ;
- visualisation des figures ;
- explorateur de contextes/séquences ;
- statistiques des résultats futurs ;
- inspection d'occurrences individuelles.

## 4. Non-objectifs

Le projet actuel ne contient pas et ne prépare pas activement :

- stratégie ;
- recommandation d'achat ou vente ;
- backtest ;
- portefeuille ;
- gestion du risque de trading ;
- simulation d'exécution ;
- PnL ;
- scanner multi-symboles ;
- sélection automatique du « meilleur setup » ;
- ML, prédiction ou classification ;
- génération de dataset ML.

Une mesure du futur du prix est un **outcome analytique**, jamais le résultat d'un trade simulé.

## 5. Principes fondamentaux

### 5.1 Causalité

Un indicateur, événement, pattern ou contexte à l'instant T ne doit utiliser que des informations disponibles au plus tard à T.

Les données situées après T ne peuvent être utilisées que dans la couche `Forward Analysis`.

### 5.2 Séparation observation / outcome

Les informations disponibles au temps T et les mesures calculées après T doivent être stockées et traitées séparément.

### 5.3 Déterminisme

À données, paramètres et version de détecteur identiques, le résultat doit être identique.

### 5.4 Explicabilité

Tout événement ou pattern doit pouvoir indiquer :

- sa définition ;
- ses paramètres ;
- sa version de calcul ;
- les valeurs ayant conduit à sa détection ;
- son timestamp d'ancrage.

### 5.5 Bougies closes

Par défaut, seuls les calculs sur bougies closes peuvent produire des événements analytiques persistés. Une bougie ouverte peut être affichée dans l'UI mais ne doit pas être confondue avec un événement confirmé.

### 5.6 UTC partout

Les timestamps persistés et échangés par l'API sont en UTC. Le frontend peut présenter une timezone locale à l'utilisateur sans modifier la donnée canonique.

### 5.7 Simplicité avant généralisation

La V1 vise BTCUSDC. Les modèles conservent un champ `symbol` lorsqu'il coûte peu, mais aucun scanner ni orchestration multi-actifs n'est construit.

### 5.8 Documentation comme contrat

Toute modification structurelle significative doit mettre à jour la documentation avant ou en même temps que le code.

## 6. Questions analytiques cibles

Le système doit permettre progressivement de répondre à des questions comme :

- Que fait le prix après un `EMA20 crosses above EMA50` ?
- Le résultat change-t-il si le RSI était entre 40–50, 50–60 ou 60–70 ?
- Que se passe-t-il lorsqu'un croisement intervient pendant un pattern confirmé ?
- Que se passe-t-il lorsqu'une séquence `RSI > 50 → EMA cross → breakout` apparaît dans une fenêtre de 10 bougies ?
- Combien d'occurrences historiques correspondent à ce contexte ?
- Quelle est la distribution des rendements futurs ?
- Quelle hausse maximale et quelle baisse maximale ont été observées dans une fenêtre future donnée ?
- Combien de bougies s'écoulent avant le plus haut ou le plus bas futur de la fenêtre ?
- À quelles dates les occurrences se sont-elles produites afin de les inspecter sur le chart ?

## 7. Critère de réussite V1

La V1 est considérée utile lorsqu'un utilisateur peut :

1. charger l'historique BTCUSDC d'un timeframe ;
2. afficher les chandeliers ;
3. activer des indicateurs ;
4. afficher des événements techniques sous forme de markers ;
5. afficher au moins un ensemble de figures chartistes déterministes ;
6. définir un contexte combinant événements, indicateurs et patterns ;
7. obtenir toutes les occurrences historiques correspondantes ;
8. calculer des outcomes futurs sur plusieurs horizons ;
9. consulter les distributions agrégées et revenir au graphique sur une occurrence donnée.

## 8. Héritage de l'ancien projet

L'ancien projet v4 était orienté plateforme de recherche quantitative complète. Ce nouveau projet repart de zéro sur un périmètre volontairement plus restreint.

La seule idée réutilisée conceptuellement est la séparation entre **contexte au moment de l'événement** et **trajectoire future observée**. Aucun composant logiciel de l'ancien projet n'est présumé réutilisable.
