# Forward Analysis — P6A

## 1. Objectif

Mesurer objectivement la trajectoire du prix **après des anchors déjà déterminés causalement**.

P6A ne simule aucune position, aucune entrée/sortie et aucun PnL.

Pipeline obligatoire :

```text
context / sequence / anchors explicites
                ↓
         liste d'anchors figée
                ↓
       lecture des bougies futures
                ↓
     outcomes par horizon en bougies
                ↓
      statistiques descriptives
```

## 2. Prix de référence

```text
reference_price = close(anchor candle)
```

Le moteur relit la bougie canonique en base pour calculer l'outcome.

## 3. Horizons

Les horizons sont exprimés en nombre de bougies du timeframe :

```text
1, 3, 5, 10, 20
```

P6A accepte des horizons de `1` à `2000` bougies.

## 4. Mesures par horizon

### Forward return

```text
(close[T+H] / close[T] - 1) * 100
```

### Max upside

```text
(max(high[T+1..T+H]) / close[T] - 1) * 100
```

### Max downside

```text
(min(low[T+1..T+H]) / close[T] - 1) * 100
```

Le résultat est généralement négatif pour une excursion baissière.

### Temps jusqu'aux excursions

- `time_to_max_upside_bars` ;
- `time_to_max_downside_bars`.

La première occurrence de l'extrême est retenue.

## 5. First-hit

Deux seuils optionnels peuvent être fournis en pourcentage :

```text
+2 % / -2 %
```

Résultat :

- `up` ;
- `down` ;
- `none` ;
- `ambiguous_same_candle`.

Si le high et le low d'une même bougie franchissent les deux seuils, l'ordre intrabougie ne peut pas être déduit de données OHLC. P6A n'invente pas cet ordre.

Les deux seuils doivent être fournis ensemble.

## 6. Censure de fin de série

Si H bougies futures ne sont pas disponibles :

```text
complete = false
incomplete_reason = end_of_series
```

L'occurrence reste visible mais elle est exclue des statistiques nécessitant un horizon complet.

## 7. Gaps futurs

Même si H lignes existent après l'anchor, P6A vérifie que les timestamps de bougies sont contigus selon le timeframe Binance.

En cas de trou :

```text
complete = false
incomplete_reason = data_gap
```

La continuité synthétique P2.2 compte comme une vraie continuité temporelle mais reste traçable avec `future_contains_synthetic`.

## 8. Provenance

Chaque occurrence conserve :

- `candle_provenance` de l'anchor ;
- `future_contains_synthetic` pour chaque horizon.

Cela permettra à P6B de comparer ou exclure les périodes utilisant le proxy historique si nécessaire.

## 9. Agrégations

Pour chaque horizon :

- total d'occurrences ;
- nombre complet / incomplet ;
- returns positifs / nuls / négatifs ;
- moyenne / médiane / min / max ;
- P25 / P75 ;
- moyenne / médiane du max upside ;
- moyenne / médiane du max downside ;
- distribution first-hit.

Seules les occurrences `complete=true` participent aux métriques numériques.

## 10. Runs reproductibles

Migration `0007_forward_analysis` ajoute `analysis_runs`.

Une ligne enregistre :

- définition du contexte, séquence ou anchors explicites ;
- timeframe ;
- horizons ;
- seuils first-hit ;
- versions P4/P5/P6 ;
- nombre d'anchors ;
- résumé statistique ;
- timestamp du run.

Les outcomes détaillés restent recalculables et ne sont pas tous persistés prématurément.

## 11. Performance P6A.v1

Le moteur P6A.v1 privilégie la correction et la traçabilité. Les bougies futures sont actuellement résolues par anchor avec un horizon borné.

Avant de lancer des recherches très larges sur plusieurs années de `1m`, il faudra benchmarker localement. Une optimisation batch/lateral-query pourra être introduite sans changer le contrat fonctionnel.

## 12. Non-objectifs

Aucun concept :

- buy/sell ;
- trade ;
- position ;
- stop-loss ;
- take-profit ;
- PnL ;
- stratégie ;
- backtest.
