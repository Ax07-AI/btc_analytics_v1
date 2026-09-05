# P5A — Méthodologie et backend P5.v2

Ce lot est **backend + documentation uniquement**. Il ne modifie pas le frontend, conformément à la règle du projet de séparer les lots backend et frontend.

## 1. Pré-requis

État attendu : P5.v1 déjà appliqué sur le projet et base migrée jusqu'à `0006_chart_patterns`.

Aucune migration supplémentaire n'est ajoutée par P5A.

## 2. Appliquer l'overlay

Extraire le contenu du ZIP à la racine :

```text
E:\Projet-dev\btc_analytics_bootstrap
```

Accepter le remplacement des fichiers.

## 3. Checks backend

```powershell
make backend-install
make backend-check
```

## 4. Reconstruire uniquement le 1d

```powershell
make patterns-build TIMEFRAME=1d
```

Le `registry_version` attendu est :

```text
p5.v2
```

Une reconstruction P5.v2 n'efface pas les anciennes lignes P5.v1 ; l'API courante filtre sur la version canonique P5.v2.

## 5. Vérifier l'API

```text
http://localhost:8000/api/v1/patterns/status?timeframe=1d
http://localhost:8000/api/v1/patterns/pivots?timeframe=1d&limit=200
http://localhost:8000/api/v1/patterns?timeframe=1d&limit=500
```

Sur les patterns, regarder en priorité :

```text
metadata.quality_score
metadata.prior_trend
metadata.*_atr
metadata.width_ratio
metadata.*line_error_atr
```

Les champs varient selon la famille.

## 6. Ce qu'il faut comparer visuellement

Ne pas valider P5A seulement sur le nombre de patterns.

Vérifier sur le chart actuel :

- Double Top/Bottom réellement précédés par une tendance ;
- H&S avec tête clairement dominante ;
- triangles dont les bornes convergent réellement ;
- wedges convergents ;
- channels avec lignes effectivement parallèles ;
- ranges horizontaux ;
- réduction des doublons ;
- cohérence du `quality_score` avec la qualité visuelle.

Le frontend actuel reste volontairement chargé : **P5B corrigera la lisibilité après validation de la méthodologie**.

## 7. Ne pas taguer P5 encore

P5A n'est qu'un jalon intermédiaire.

Le tag final :

```text
p5-chart-patterns
```

ne sera créé qu'après P5B et validation visuelle finale.

## 8. Documentation obligatoire

Lire :

```text
docs/CHART_PATTERN_METHODOLOGY.md
```

Ce document devient la source canonique pour toute IA qui modifie les figures chartistes.
