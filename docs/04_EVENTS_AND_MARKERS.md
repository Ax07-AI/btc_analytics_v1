# Events & Markers

## 1. Event = fait analytique ponctuel

Un event représente une transition ou condition ponctuelle remarquable.

Exemple de croisement haussier EMA :

```text
à T-1 : EMA20 <= EMA50
à T   : EMA20 >  EMA50
=> event ema_cross_up à T
```

La définition exacte fait partie du contrat du détecteur.

## 2. Identité logique

Un event doit être idempotent pour :

- symbole ;
- timeframe ;
- timestamp ;
- event type ;
- paramètres ;
- version du détecteur.

Deux relances du détecteur ne doivent pas créer deux occurrences identiques.

## 3. Evidence

Un event conserve suffisamment d'information pour être expliqué.

Pour `ema_cross_up`, l'evidence peut contenir :

- EMA fast à T-1 ;
- EMA slow à T-1 ;
- EMA fast à T ;
- EMA slow à T ;
- paramètres 20/50.

L'evidence n'a pas besoin de dupliquer tout le contexte de marché.

## 4. Direction descriptive

Un event peut être tagué :

- `bullish`
- `bearish`
- `neutral`

Cette direction décrit la convention du motif, jamais une action recommandée.

## 5. Types initiaux possibles

### Croisements

- `ema_cross_up`
- `ema_cross_down`
- `macd_cross_up`
- `macd_cross_down`

### Seuils

Préférer les transitions aux états permanents :

- `rsi_crosses_above_70`
- `rsi_crosses_below_70`
- `rsi_crosses_above_50`
- `rsi_crosses_below_50`

Le contexte peut ensuite filtrer `RSI between 50 and 60` sans créer un event à chaque bougie.

### Prix

- `price_breaks_n_period_high`
- `price_breaks_n_period_low`

## 6. Marker

Le marker est construit pour l'UI à partir d'un event ou d'une transition de pattern.

Attributs UI typiques :

- timestamp ;
- position haut/bas ;
- forme ;
- label ;
- tooltip ;
- catégorie.

La couleur et l'icône sont des décisions de présentation, pas des propriétés métier critiques.

## 7. Filtrage

L'API/UI doit pouvoir filtrer par :

- type ;
- période ;
- timeframe ;
- direction descriptive ;
- version si nécessaire.

## 8. Pas de notion de « qualité » orientée trading

La V1 ne note pas un événement comme « bon », « mauvais » ou « profitable ».

Des statistiques post-événement peuvent montrer son comportement historique, mais elles restent séparées de la détection.
