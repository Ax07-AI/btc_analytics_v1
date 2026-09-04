# Figures chartistes

## 1. Difficulté spécifique

Une figure chartiste est moins objective qu'un croisement de deux séries. Pour rester exploitable, chaque détecteur doit être :

- paramétré ;
- déterministe ;
- explicable ;
- causal ;
- testable sur des fixtures synthétiques.

## 2. Fondation : pivots / swing points

La plupart des figures seront construites à partir de pivots hauts/bas.

Attention : certains algorithmes de pivot « confirment » un pivot avec N bougies à droite. Dans ce cas, le timestamp du sommet physique et le timestamp auquel le système **pouvait savoir** qu'il s'agissait d'un pivot sont différents.

Le système doit conserver cette distinction.

Exemple conceptuel :

- `pivot_price_time` : moment du sommet ;
- `known_at` : moment où suffisamment de bougies existaient pour le confirmer.

Toute logique causale utilise `known_at`.

## 3. Instance de pattern

Une instance contient :

- `pattern_type` ;
- `symbol` ;
- `timeframe` ;
- `started_at` ;
- pivots structurants ;
- géométrie ;
- paramètres ;
- detector version ;
- état courant.

## 4. Transitions d'état

Le modèle recommandé :

```text
forming → confirmed
forming → invalidated
confirmed → invalidated   (si la définition l'autorise)
forming → expired         (optionnel)
```

Chaque transition est horodatée avec le moment où l'état est devenu connaissable.

## 5. Anchor analytique

Pour une analyse « après confirmation du pattern », l'anchor est `confirmed_at`, pas le premier pivot historique.

Pour une question portant sur la phase de formation, un autre anchor explicite pourra être utilisé, mais il devra respecter la connaissance disponible à cet instant.

## 6. Géométrie

Le pattern doit exposer ce qui est nécessaire pour le chart :

- pivots ;
- lignes de tendance ;
- neckline ;
- borne haute/basse ;
- zone de breakout si pertinente.

Une structure JSONB versionnée est adaptée aux géométries variables.

## 7. Candidats V1

À réduire et préciser avant P6 :

- double top ;
- double bottom ;
- triangle ascendant ;
- triangle descendant ;
- triangle symétrique ;
- head & shoulders ;
- inverse head & shoulders.

On ne doit pas implémenter toute figure connue. Une figure n'entre en V1 que si sa définition peut être écrite précisément.

## 8. Score / confiance

Un éventuel score doit représenter la conformité géométrique aux règles, pas une probabilité de hausse ou de baisse.

Exemples possibles :

- symétrie des épaules ;
- écart relatif entre deux sommets ;
- nombre de touches ;
- qualité d'ajustement d'une droite.

## 9. Tests

Pour chaque pattern :

- cas positif synthétique ;
- cas presque valide mais rejeté ;
- invalidation ;
- causalité ;
- stabilité lors de l'ajout de bougies futures ;
- exactitude du timestamp `known_at` / `confirmed_at` ;
- sérialisation de la géométrie.
