# ZigZag causal — P7C-A

## Objectif

Ajouter un indicateur structurel ZigZag lisible sur BTCUSDC sans introduire de look-ahead et sans modifier le moteur de figures chartistes P5.

## Définition canonique `p7c.v1`

```text
key          = zigzag_atr_14_2
ATR          = Wilder ATR 14 (même implémentation que P4)
reversal     = 2.0 × ATR14
source       = bougies closes uniquement
```

Le seuil est **verrouillé à l'ATR de la bougie du candidat pivot**. Une variation ultérieure de volatilité ne modifie donc pas rétroactivement le seuil nécessaire pour confirmer cet extrême.

## Causalité

Un swing possède deux temps distincts :

```text
pivot_time    = bougie où l'extrême géométrique se trouve réellement
confirmed_at  = première bougie close où le retournement requis est observable
```

Le point peut être dessiné sur `pivot_time`, mais toute logique analytique future devra considérer ce swing disponible uniquement à partir de `confirmed_at`.

### Ambiguïté OHLC

Si une bougie crée un nouvel extrême et traverse aussi le seuil de retournement correspondant dans cette même bougie, l'ordre high/low intrabougie est inconnu.

P7C-A ne confirme donc pas ce nouvel extrême sur la même bougie. Il reste candidat jusqu'à une bougie ultérieure qui confirme le retournement sans ambiguïté.

## Mesures persistées

Pour chaque swing confirmé :

- `kind`: `high` ou `low` ;
- `pivot_time` ;
- `confirmed_at` ;
- `price` ;
- `atr_at_pivot` ;
- `reversal_threshold` ;
- `amplitude_pct` : mouvement signé depuis le swing précédent ;
- `amplitude_atr` : même mouvement divisé par l'ATR du swing précédent ;
- `bars_from_previous` ;
- provenance de la bougie pivot ;
- provenance de la bougie de confirmation.

Le premier swing n'a pas d'amplitude ni de distance depuis un swing précédent.

## Stockage

Migration `0009_zigzag`, table `zigzag_swings`.

Le ZigZag reste séparé de :

- `indicator_snapshots` : un ZigZag n'est pas une simple valeur connue au temps du pivot ;
- `price_pivots` P5 : les figures chartistes existantes continuent d'utiliser leur moteur propre ;
- `technical_events` : aucune transition ZigZag n'est convertie en event en P7C-A.

Cette séparation évite toute fuite temporelle implicite et permet une comparaison P5 ↔ ZigZag ultérieure sans modifier l'historique actuel.

## API

```text
GET /api/v1/zigzag/registry
GET /api/v1/zigzag/status?timeframe=1d
GET /api/v1/zigzag/swings?timeframe=1d
```

Filtres disponibles sur `/swings` :

```text
from
 to
confirmed_before
limit
```

`confirmed_before` est prévu pour les consommateurs causaux : un swing dont le `pivot_time` est ancien mais dont la confirmation est postérieure à la date demandée ne sera pas retourné.

## Build

```powershell
make zigzag-build TIMEFRAME=1d
make zigzag-build-all
```

Le build est idempotent par registry/timeframe : la version `p7c.v1` est reconstruite intégralement à partir des bougies closes canoniques.

## Non-objectifs P7C-A

- aucun frontend ;
- aucun réglage utilisateur du multiplicateur ;
- aucun ZigZag `%` ;
- aucun event ZigZag ;
- aucune condition Context Explorer ;
- aucune modification des figures P5 ;
- aucune notion de signal de trading.

## P7C-B — Projection frontend

Le frontend consomme directement les contrats P7C-A :

```text
GET /api/v1/zigzag/registry
GET /api/v1/zigzag/status
GET /api/v1/zigzag/swings
```

La ligne TradingView est dessinée aux `pivot_time` pour conserver la géométrie attendue d'un ZigZag. Cela ne signifie pas que le pivot était connu à cette date : la sidebar affiche son `confirmed_at` séparément.

Les labels `HH/LH/HL/LL` sont purement descriptifs et calculés à partir de la suite de swings déjà confirmés retournée par l'API. Ils ne créent aucun `technical_event` et ne sont pas utilisables dans P6/P7 comme condition tant qu'un contrat backend causal dédié n'a pas été ajouté.

P7C-B ne modifie pas les pivots P5 ni la détection des figures chartistes.
