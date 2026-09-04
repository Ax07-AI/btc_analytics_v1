# Forward Price Analysis

## 1. But

Mesurer objectivement ce que le prix a fait après un anchor déjà sélectionné.

Cette couche répond à :

> « Après ce type d'événement/contexte/séquence, quelle trajectoire de prix a été observée ? »

Elle ne répond pas à :

> « Quelle stratégie aurait gagné de l'argent ? »

## 2. Prix de référence

Par défaut :

```text
reference_price = close(anchor candle)
```

Toute variante future doit être explicitement nommée et ne pas être confondue avec la référence par défaut.

## 3. Horizons

Les horizons sont exprimés en nombre de bougies du timeframe de l'anchor.

Exemples : `1, 3, 6, 12, 24, 48`.

Avantage : une définition fonctionne naturellement sur 15m, 1h ou 4h sans convertir implicitement les unités.

## 4. Mesures par horizon H

### Forward return

```text
(close[T+H] / close[T]) - 1
```

### Max upside excursion

Maximum des `high` de `T+1 ... T+H` relativement au prix de référence.

### Max downside excursion

Minimum des `low` de `T+1 ... T+H` relativement au prix de référence.

Ces termes sont volontairement neutres et évitent `favorable/adverse`, qui suppose une position.

### Time to max upside

Nombre de bougies entre T et la première occurrence du plus haut utilisé pour l'excursion maximale.

### Time to max downside

Nombre de bougies entre T et la première occurrence du plus bas utilisé pour l'excursion minimale.

### First-hit

Pour deux seuils paramétrés, par exemple `+2%` et `-2%` :

- lequel est touché en premier ;
- en combien de bougies ;
- ou `none` si aucun n'est touché dans H.

Si high et low d'une même candle franchissent les deux seuils, l'ordre intrabougie est inconnu à partir de seules données OHLC. Le résultat doit être `ambiguous_same_candle`, pas inventé.

## 5. Censure de fin de série

Une occurrence trop proche de la dernière bougie ne possède pas forcément H bougies futures.

Elle doit être :

- incluse comme occurrence ;
- marquée `incomplete` pour l'horizon concerné ;
- exclue des agrégations nécessitant l'horizon complet, sauf mode explicite contraire.

## 6. Agrégations

Pour chaque horizon :

- nombre d'occurrences complètes ;
- moyenne ;
- médiane ;
- minimum / maximum ;
- quantiles principaux ;
- proportion de returns positifs / nuls / négatifs ;
- moyenne/médiane des excursions ;
- distribution first-hit.

Ces statistiques sont descriptives. Elles ne constituent pas une validation de stratégie.

## 7. Comparaison de sous-contextes

L'outil doit permettre de comparer :

```text
EMA cross + RSI 40..50
vs
EMA cross + RSI 50..60
vs
EMA cross + RSI 60..70
```

La comparaison doit toujours afficher le nombre d'occurrences afin d'éviter d'interpréter de très petits échantillons comme équivalents à de gros historiques.

## 8. Baseline optionnelle

Une baseline descriptive peut comparer un contexte à tous les anchors possibles du même timeframe/période ou à un ensemble de référence explicitement défini.

Elle ne doit pas être nommée « alpha », « edge » ou « profitability » dans la V1.

## 9. Causalité absolue

Processus obligatoire :

```text
1. résoudre les anchors sans voir le futur
2. figer la liste d'anchors
3. calculer les outcomes futurs
4. agréger
```

Le moteur ne peut pas supprimer une occurrence parce que son outcome est mauvais ou incomplet, sauf règle statistique explicite et rapportée.

## 10. Navigation vers le chart

Chaque occurrence d'un résultat doit permettre d'ouvrir le graphique :

- au bon timeframe ;
- centré autour de l'anchor ;
- avec les events/patterns qui ont formé le contexte ;
- avec une zone future facultative pour inspection visuelle.
