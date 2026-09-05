# Contextes et séquences — P6A

## 1. But

Cette couche sélectionne des **anchors causaux** avant toute lecture du futur.

Elle répond à des questions comme :

```text
EMA20 croise EMA50 à la hausse
AND RSI14 entre 50 et 60
AND triangle ascendant confirmé dans les 3 bougies précédentes
```

ou :

```text
RSI croise 50 à la hausse
THEN dans les 5 bougies
EMA20 croise EMA50 à la hausse
THEN dans les 8 bougies
pattern confirmé
```

Elle ne calcule aucun outcome futur.

## 2. Anchor

Un anchor P6A peut être :

- un `technical_event` P4 ;
- une `pattern_transition` P5.

Le timestamp de l'anchor correspond à une bougie close du même timeframe. Le prix de référence canonique est le `close` de cette bougie.

## 3. Conditions de contexte

P6A supporte une conjonction `AND` de conditions.

### Indicateur au temps T

Opérateurs :

- `gt` ;
- `gte` ;
- `lt` ;
- `lte` ;
- `eq` ;
- `between`.

Exemple :

```json
{
  "kind": "indicator",
  "indicator_key": "rsi_14",
  "op": "between",
  "min_value": 50,
  "max_value": 60
}
```

La valeur provient du `indicator_snapshot` au timestamp exact de l'anchor.

### Event contemporain ou récent

```json
{
  "kind": "event",
  "event_type": "volume_spike",
  "within_previous_bars": 3
}
```

`0` signifie la même bougie que l'anchor.

### Transition de pattern contemporaine ou récente

```json
{
  "kind": "pattern_transition",
  "pattern_type": "ascending_triangle",
  "status": "confirmed",
  "within_previous_bars": 3,
  "min_quality_score": 75
}
```

Le `quality_score` provient du pattern P5.v2 correspondant. Il est calculé sans outcome futur.

## 4. Résolution de contexte

Processus :

```text
1. sélectionner les anchors candidats
2. charger uniquement les données contemporaines / antérieures nécessaires
3. appliquer toutes les conditions
4. figer les occurrences retenues
5. retourner leur evidence
```

Chaque occurrence reçoit un `occurrence_key` déterministe.

## 5. Séquences

Une séquence contient de 2 à 10 étapes. Chaque étape est un event ou une transition de pattern.

Chaque étape après la première définit `within_bars`, par exemple :

```json
{
  "steps": [
    {
      "item": {"kind": "event", "event_type": "rsi_cross_50_up"}
    },
    {
      "item": {"kind": "event", "event_type": "ema_20_cross_50_up"},
      "within_bars": 5
    }
  ]
}
```

L'anchor d'une séquence est **toujours sa dernière étape** en P6A.

Pour éviter les duplications combinatoires, P6A choisit pour chaque étape la correspondance antérieure valide la plus proche de l'étape suivante. Cette règle est déterministe et documentée ; une future version pourra exposer d'autres politiques de chemin si le besoin analytique le justifie.

## 6. Conditions finales d'une séquence

Une séquence peut recevoir `final_conditions`. Elles sont évaluées au timestamp de la dernière étape avec les mêmes règles que pour un contexte.

Exemple :

```text
RSI50↑
THEN <= 5 bars EMA20/50↑
AND au dernier timestamp ADX14 > 25
```

## 7. Causalité

Interdictions :

- utiliser une valeur d'indicateur postérieure à l'anchor ;
- utiliser l'état final d'un pattern avant sa transition effective ;
- supprimer un anchor parce que son outcome futur est mauvais ;
- choisir le chemin d'une séquence à partir de ce qui se produit après sa dernière étape.

## 8. Limites P6A.v1

- logique de contexte = `AND` uniquement ;
- pas encore de groupes `OR` imbriqués ;
- max 25 conditions ;
- max 10 étapes de séquence ;
- lookback d'une condition / étape borné à 500 bougies ;
- max 5000 occurrences par résolution.

Ces limites protègent les temps de réponse et gardent le contrat simple avant P6B.
