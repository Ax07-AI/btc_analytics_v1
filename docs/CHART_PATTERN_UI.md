# Chart Pattern UI — contrat P5B

Ce document définit le contrat de visualisation des figures chartistes P5.v2 dans TradingView Lightweight Charts™.

Il complète `docs/CHART_PATTERN_METHODOLOGY.md`. Le backend décide **quelles figures existent** ; le frontend décide uniquement **comment les inspecter sans rendre le chart illisible**.

## Objectifs

- rendre les patterns lisibles sans masquer le prix ;
- privilégier la qualité à la quantité ;
- permettre l'inspection d'une figure individuelle ;
- ne jamais modifier le sens métier ou le statut d'un pattern côté frontend ;
- conserver les timestamps causaux fournis par le backend.

## Vue par défaut

La vue par défaut doit appliquer :

```text
status = confirmed
quality_score >= 70
maximum overlays = 6
pivots globaux = off
pattern markers = on, confirmed only
```

Les figures sont classées d'abord par `quality_score` décroissant, puis par date de détection décroissante.

Le seuil de qualité est un **filtre de lisibilité**, pas une probabilité de succès.

## Focus pattern

Un clic sur une figure de la liste active le mode focus :

- une seule figure reste dessinée ;
- le chart zoome automatiquement de `start_time` à `end_time` avec une marge de 25 % ;
- les segments de la figure sélectionnée sont plus épais ;
- ses pivots constitutifs sont affichés automatiquement ;
- toutes ses transitions disponibles peuvent être affichées ;
- un panneau d'inspection affiche état, qualité, tendance préalable, timestamps, breakout et métriques P5.v2 disponibles.

Le bouton `Quitter le focus` restaure le mode multi-pattern filtré.

## Styles

- `forming` : pointillé, discret ;
- `confirmed` : ligne pleine ;
- `failed` : masqué par défaut, orange si activé ;
- `invalidated` : masqué par défaut, rouge si activé ;
- sélection : épaisseur renforcée.

Les couleurs codent l'état, pas une recommandation de trading.

## Markers

Hors focus, seuls les markers `confirmed` sont rendus pour réduire le bruit.

En focus, les transitions du pattern sélectionné peuvent être rendues afin de comprendre sa chronologie.

## Pivots

Les pivots globaux restent désactivés par défaut. Ils peuvent être activés pour audit, mais ne sont pas nécessaires à l'usage normal.

En focus, les pivots constitutifs du pattern sélectionné sont affichés automatiquement, indépendamment du toggle global.

## Performance

P5B ne doit jamais recréer des dizaines de séries pour tous les patterns chargés :

- maximum 6 figures hors focus ;
- une seule figure en focus ;
- liste UI plafonnée à 24 figures filtrées ;
- le backend reste la source de vérité et le frontend ne recalcule aucun pattern.

## Validation visuelle

Valider au minimum sur `1d`, `4h` et `1h` :

1. le prix reste lisible avec les overlays par défaut ;
2. le slider de qualité réduit correctement le nombre de figures ;
3. `confirmed` est le seul statut actif au premier chargement ;
4. sélectionner une figure isole et centre correctement sa géométrie ;
5. ses pivots apparaissent sans activer les pivots globaux ;
6. quitter le focus revient au mode filtré ;
7. les toggles d'indicateurs ne cassent ni le focus ni le zoom ;
8. `failed` et `invalidated` restent masqués tant qu'ils ne sont pas explicitement activés.
