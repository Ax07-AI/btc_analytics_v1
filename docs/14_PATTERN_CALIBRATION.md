# P8A — Pattern Validation & Calibration Backend

## 1. Objectif

P8A rend la détection P5 observable et comparable sans modifier le moteur de production.

Le problème à résoudre n'est pas seulement « combien de figures sont détectées ? », mais :

- quels swings ont servi de candidat ;
- quelle règle P5.v2 a été satisfaite ou violée ;
- quelles métriques ATR/géométriques expliquent le résultat ;
- comment le résultat change si l'on utilise les pivots locaux P5 ou les swings ZigZag P7C ;
- si un candidat P5 accepté par les règles a ensuite été supprimé par la déduplication causale.

## 2. Références méthodologiques

Les définitions qualitatives restent celles documentées dans `CHART_PATTERN_METHODOLOGY.md`.

Références principales :

- ChartSchool — Double Top / Double Bottom, Head & Shoulders, triangles, wedges, channels et rectangles : <https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns>
- Lo, Mamaysky & Wang (2000), *Foundations of Technical Analysis*: <https://www.nber.org/papers/w7613>

Ces références motivent l'usage d'une séquence d'extrema et de propriétés géométriques. Les seuils ATR, erreurs de régression et règles de causalité restent des choix propres au projet.

## 3. Version

```text
calibration_version = p8.v1
pattern_registry     = p5.v2
zigzag_registry      = p7c.v1
```

P8A ne crée pas `p5.v3`. Les patterns affichés et utilisés par P6/P7 restent ceux de `p5.v2`.

## 4. Sources de pivots comparées

### `p5_pivots`

Pivots locaux P5 : fenêtre 3/3, prominence minimale normalisée ATR, confirmation causale après les bougies de droite.

### `zigzag_p7c`

Swings ZigZag causaux ATR14 × 2.0. Le pivot est dessiné à `pivot_time`, mais n'est disponible qu'à `confirmed_at`.

Les deux sources sont converties vers le même contrat `PivotPoint`, puis les **mêmes détecteurs P5.v2** sont appelés.

## 5. Fenêtres candidates

Après alternance high/low :

```text
3 pivots → double top / double bottom
5 pivots → H&S / inverse H&S
6 pivots → triangles / wedges / channels / range
```

Une fenêtre candidate est diagnostiquée même si elle est rejetée.

## 6. Diagnostics de rejet

Exemples de codes P8A :

### Double top / bottom

- `spacing_too_short`
- `spacing_too_long`
- `outer_levels_too_far_apart`
- `intermediate_retracement_too_shallow`
- `prior_trend_conflict`

### Head & Shoulders

- `shoulders_too_asymmetric`
- `neckline_points_too_asymmetric`
- `head_not_prominent_enough`
- `invalid_time_order`
- `time_symmetry_out_of_range`
- `prior_trend_conflict`

### Géométrie

- `duration_too_short`
- `duration_too_long`
- `trendline_fit_error_too_high`
- `trendline_bounds_crossed`
- `structure_too_narrow`
- `geometry_not_classified`
- `parallel_lines_have_no_apex`
- `apex_not_in_future`
- `apex_too_far`

L'ordre de la liste suit autant que possible l'ordre des garde-fous du détecteur P5. Le premier élément est exposé comme `primary_rejection_reason` dans l'API.

## 7. Métriques

Les métriques sont les mêmes grandeurs que P5.v2, selon la famille :

- spacing en bougies ;
- mismatch de niveaux en ATR ;
- profondeur en ATR ;
- prior trend / force / pente normalisée ;
- symétrie épaules/neckline/temps ;
- prominence de la tête ;
- pente des trendlines en ATR/bar ;
- erreur de fit en ATR ;
- largeur initiale/finale en ATR ;
- contraction `width_ratio` ;
- apex théorique.

Pour les candidats `p5_pivots` acceptés, P8A ajoute aussi :

```text
retained_in_p5_registry = true | false
```

Cela sépare le passage des règles de la suppression de doublons.

## 8. Stockage

Migration `0010_pattern_calibration` :

```text
pattern_calibration_runs
pattern_candidate_diagnostics
```

Le rebuild remplace le snapshot P8A du symbole/timeframe/version. Il ne modifie aucune ligne de `chart_patterns`, `price_pivots` ou `zigzag_swings`.

## 9. Commandes

```powershell
make patterns-calibrate TIMEFRAME=1d
make patterns-calibrate-all
```

Prérequis :

```powershell
make patterns-build TIMEFRAME=1d
make zigzag-build TIMEFRAME=1d
```

## 10. API

```text
GET /api/v1/pattern-calibration/registry
GET /api/v1/pattern-calibration/status?timeframe=1d
GET /api/v1/pattern-calibration/candidates?timeframe=1d
GET /api/v1/pattern-calibration/summary?timeframe=1d
```

Filtres candidats :

```text
pivot_sources=p5_pivots|zigzag_p7c
pattern_types=...
candidate_families=double|head_shoulders|geometry
accepted=true|false
```

## 11. Interprétation

Une différence P5 vs ZigZag n'est **pas** automatiquement une erreur.

Elle peut venir de :

- densité différente des extrema ;
- emplacement différent des swings ;
- date de confirmation différente ;
- fenêtre candidate différente ;
- déduplication P5 ;
- seuils P5 trop permissifs ou trop stricts.

P8B devra permettre l'inspection visuelle avant toute modification des seuils de production.

## 12. Causalité

P8A n'utilise aucun outcome futur pour décider qu'une figure est valide. Les dates `confirmed_at` des pivots/swings sont conservées et `detected_at` d'un candidat est le maximum des confirmations de ses points constitutifs.

Les breakouts/invalidations restent ceux du moteur P5.v2 et sont donc évalués exactement comme avant.


## 13. P8B — inspection frontend

P8B consomme le snapshot P8A sans modifier son contenu. L'objectif est de rendre les diagnostics inspectables avant toute proposition P8C.

Le workbench expose :

- comparaison P5 pivots / ZigZag P7C ;
- filtres des candidats ;
- acceptation ou rejet et raisons ordonnées ;
- métriques P5.v2 ;
- flags diagnostiques ;
- points avec temps géométrique et temps de confirmation ;
- `detected_at` ;
- `retained_in_p5_registry` pour les candidats P5 concernés.

La sélection d'un candidat ajoute son inspection sans modifier la fenêtre visible du chart. Une action explicite `Voir sur le chart` charge si nécessaire la fenêtre historique correspondante, fusionne ces données avec celles déjà chargées, puis centre le chart. L'overlay diagnostic dédié relie les points fournis par P8A et ne reconstruit aucune règle géométrique dans le frontend.

P8B ne produit aucun matching automatique 1:1 entre un candidat `p5_pivots` et un candidat `zigzag_p7c`. La comparaison reste visuelle et statistique.

Aucun seuil P5.v2 ne doit être modifié avant inspection du corpus et décision explicite P8C.
