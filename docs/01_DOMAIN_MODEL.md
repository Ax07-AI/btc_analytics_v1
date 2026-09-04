# Modèle métier canonique

## 1. Candle

Une `candle` représente une bougie OHLCV Binance pour un `symbol`, un `timeframe` et un intervalle temporel.

Champs conceptuels :

- `symbol`
- `timeframe`
- `open_time`
- `close_time`
- `open`
- `high`
- `low`
- `close`
- `volume`
- données Binance complémentaires utiles si conservées
- état `closed`

Identité canonique : `(symbol, timeframe, open_time)`.

## 2. Indicator Definition

Une `indicator_definition` décrit un calcul technique versionné.

Exemples :

- `ema(period=20)`
- `rsi(period=14)`
- `macd(fast=12, slow=26, signal=9)`

Elle possède :

- une clé stable ;
- des paramètres ;
- une version d'algorithme ;
- une politique de warm-up ;
- un ou plusieurs composants de sortie.

## 3. Indicator Value

Une `indicator_value` est une valeur calculée pour une candle donnée.

Exemples :

- `ema_20.value = 62450.2`
- `rsi_14.value = 57.4`
- `macd.line`, `macd.signal`, `macd.histogram`

Une valeur d'indicateur ne porte aucune sémantique d'achat ou vente.

## 4. Event

Un `event` est un fait ponctuel détectable à un timestamp T à partir d'informations disponibles à T.

Exemples :

- `ema_cross_up`
- `ema_cross_down`
- `rsi_enter_above_70`
- `rsi_exit_below_70`
- `macd_cross_up`
- `price_breaks_n_period_high`

Un event contient :

- type ;
- timestamp d'anchor ;
- direction descriptive facultative (`bullish`, `bearish`, `neutral`) ;
- paramètres ;
- version du détecteur ;
- evidence permettant d'expliquer la détection.

`bullish` décrit le sens mathématique/graphique de l'événement ; ce n'est pas une recommandation de trading.

## 5. Pattern

Un `pattern` est une structure chartiste qui existe sur une plage temporelle et peut évoluer.

Un pattern possède :

- un type ;
- un début ;
- des points/pivots structurants ;
- une géométrie ;
- des paramètres de détecteur ;
- une version ;
- un état courant.

## 6. Pattern Transition

Une `pattern_transition` est un changement d'état ponctuel et horodaté d'un pattern.

États usuels :

- `forming`
- `confirmed`
- `invalidated`
- `expired` si une règle temporelle le nécessite

L'historique des transitions est plus important que le seul état courant pour garantir la causalité et permettre l'analyse historique.

## 7. Marker

Un `marker` est une projection visuelle d'un `event` ou d'une `pattern_transition`.

Il n'est pas une source de vérité métier et n'a pas besoin d'une table canonique en V1.

Exemples UI :

- flèche au-dessus d'une bougie ;
- icône ;
- label court ;
- tooltip d'evidence.

## 8. Context

Un `context` est une expression logique évaluée à un timestamp anchor.

Exemple :

```text
EMA20 crosses above EMA50
AND RSI14 >= 50
AND RSI14 < 60
AND triangle_ascending is confirmed or was confirmed within last 3 candles
```

Le contexte sélectionne des occurrences ; il ne contient aucun outcome futur.

## 9. Sequence

Une `sequence` impose un ordre temporel entre plusieurs conditions ou événements.

Exemple :

```text
A: RSI crosses above 50
THEN within 5 candles
B: EMA20 crosses above EMA50
THEN within 8 candles
C: triangle breakout confirmation
```

L'anchor de la séquence doit être explicite, généralement le timestamp de la dernière étape.

## 10. Anchor

Un `anchor` est le timestamp à partir duquel on observe le futur du prix.

Il peut provenir :

- directement d'un event ;
- d'une transition de pattern ;
- d'une occurrence de contexte ;
- de la dernière étape d'une séquence.

Le prix de référence par défaut est le `close` de la candle d'anchor, sauf définition explicite contraire.

## 11. Forward Outcome

Un `forward_outcome` décrit la trajectoire du prix **après** un anchor sur un horizon donné.

Exemples :

- rendement après H bougies ;
- excursion haussière maximale ;
- excursion baissière maximale ;
- nombre de bougies jusqu'au plus haut ;
- nombre de bougies jusqu'au plus bas ;
- premier franchissement d'un seuil positif/négatif.

Un outcome ne fait jamais partie des critères qui ont sélectionné son propre anchor.

## 12. Occurrence

Une `occurrence` est une correspondance historique concrète d'un event, pattern, context ou sequence.

Elle doit être navigable vers son timestamp sur le graphique.
