# Événements techniques — P4.v1

## Principe

Un `event` est un **fait ponctuel horodaté** produit à partir des bougies closes et des valeurs d'indicateurs connues au même instant. Il ne signifie jamais `BUY`, `SELL`, `LONG` ou `SHORT`.

Le registry est `backend/app/events/registry.py`, version `p4.v1`.

## Événements P4.v1

### Tendance

- EMA9/20 cross up/down ;
- EMA20/50 cross up/down ;
- EMA50/200 cross up/down ;
- close / EMA200 cross up/down.

### Momentum

- RSI entrée/sortie sous 30 ;
- RSI cross 50 up/down ;
- RSI entrée/sortie au-dessus de 70 ;
- MACD line/signal cross up/down ;
- histogramme MACD cross zéro ;
- ROC12 cross zéro.

### Force

- ADX14 cross 25 up/down ;
- +DI/-DI cross up/down.

### Volatilité

- clôture franchissant la bande Bollinger supérieure ;
- clôture franchissant la bande Bollinger inférieure.

### Structure

- high courant > Donchian upper des 20 bougies précédentes ;
- low courant < Donchian lower des 20 bougies précédentes.

### Volume / flux

- volume ratio20 franchit 1,5 à la hausse ;
- MFI entrée/sortie sous 20 ;
- MFI entrée/sortie au-dessus de 80.

## Cross

Un cross est détecté uniquement lorsqu'il y a changement de côté entre `T-1` et `T`. Une condition qui reste vraie pendant plusieurs bougies ne produit pas un nouvel événement à chaque bougie.

## Evidence

Chaque événement conserve un `payload` minimal avec les valeurs ayant déclenché la règle. Les futures couches de contexte utiliseront les snapshots d'indicateurs complets au timestamp de l'événement, plutôt que d'alourdir chaque event avec toutes les features.

## Marker

Le marker TradingView est une projection UI du `TechnicalEvent`. Le registry fournit :

- label ;
- direction ;
- position du marker ;
- forme ;
- texte court.

Ces propriétés de rendu ne transforment pas l'événement en signal de trading.

## Provenance

`candle_provenance` est conservée sur l'événement. Une future analyse pourra choisir d'inclure ou d'exclure les événements détectés sur la continuité `synthetic_proxy`.
