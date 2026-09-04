# Indicateurs canoniques — P4.v1

## Principe

Un indicateur est une **série descriptive calculée uniquement à partir de bougies closes disponibles au timestamp considéré**. Un indicateur ne porte aucune décision de trading.

La définition canonique est centralisée dans `backend/app/indicators/registry.py` et versionnée `p4.v1`.

## Familles P4.v1

### Tendance

- SMA 20, 50, 100, 200 ;
- EMA 9, 20, 50, 100, 200.

Les EMA sont initialisées par la SMA des `period` premières valeurs, puis utilisent `alpha = 2 / (period + 1)`.

### Momentum

- RSI 14, lissage Wilder ;
- delta RSI sur une bougie ;
- Stochastic RSI 14/14/3/3 ;
- ROC 12 ;
- MACD 12/26/9, signal et histogramme.

### Volatilité

- ATR 14, lissage Wilder ;
- ATR 14 en pourcentage du close ;
- Bollinger 20/2 ;
- largeur Bollinger en pourcentage ;
- position du close dans les bandes.

L'écart-type Bollinger est l'écart-type population de la fenêtre 20.

### Force de tendance

- ADX 14 ;
- +DI 14 ;
- -DI 14.

### Volume / flux

- Volume SMA 20 ;
- ratio volume / SMA20 ;
- OBV ;
- MFI 14 ;
- CMF 20 ;
- rolling VWAP 20 basé sur typical price × base volume.

Le rolling VWAP 20 n'est pas un session VWAP ni un Anchored VWAP.

### Structure

- Donchian upper/lower 20 calculés sur les **20 bougies précédentes, current exclue** ;
- position dans Donchian ;
- plus haut / plus bas précédents sur 20, 50, 100 bougies ;
- distance au high/low précédent 20.

### Valeurs dérivées

- distance close → EMA20/50/200 en % ;
- pente EMA20/50/200 = variation % sur une bougie ;
- RSI delta ;
- ATR% ;
- BB width/position ;
- volume ratio ;
- Donchian position.

## Warm-up

Une valeur non définie pendant sa phase de warm-up est persistée en `null`. Aucun remplissage artificiel, backward fill ou utilisation de données futures n'est autorisé.

Exemples :

- SMA20 : première valeur après 20 bougies ;
- EMA200 : première valeur après 200 bougies ;
- RSI14 : après 14 changements close-to-close ;
- ADX14 : après constitution des DI/DX puis du premier ADX ;
- Donchian20 : première valeur sur la 21e bougie, puisque la bougie courante est exclue du canal précédent.

## Provenance

Chaque snapshot conserve `candle_provenance` :

- `native` ;
- `synthetic_proxy`.

Les indicateurs peuvent donc rester continus sur la période reconstruite tout en permettant aux analyses futures de filtrer les occurrences issues du proxy.

## Stockage

`indicator_snapshots` contient une ligne par bougie close et par `registry_version`, avec les valeurs dans un document JSON/JSONB. Cette décision privilégie l'évolutivité du registry en V1. La taille réelle sur le timeframe `1m` devra être mesurée avant généralisation complète.

## Rebuild P4.v1

La commande :

```text
make analysis-build TIMEFRAME=1d
```

recalcule de manière déterministe toute la série du timeframe et remplace uniquement les données `p4.v1` de ce timeframe dans la transaction courante.
