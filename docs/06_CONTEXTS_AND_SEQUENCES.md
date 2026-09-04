# Contextes & Séquences

## 1. But

Permettre de poser des questions combinées sans coder une nouvelle règle spécifique pour chaque étude.

## 2. Context

Un contexte est évalué sur un anchor donné.

Types de conditions :

### Event condition

```text
event.type == ema_cross_up at anchor
```

### Indicator condition

```text
rsi_14.value >= 50 AND rsi_14.value < 60 at anchor
```

### Pattern condition

Exemples :

```text
ascending_triangle status == confirmed at anchor
```

ou

```text
ascending_triangle confirmed within previous 3 candles
```

### Price condition

Exemples futurs possibles :

- close above EMA200 ;
- volume above rolling average ;
- candle body/range condition.

## 3. Opérateurs

V1 doit commencer avec :

- `AND`
- `OR`
- comparaisons `=`, `!=`, `<`, `<=`, `>`, `>=`
- `between`
- fenêtre temporelle exprimée en nombre de bougies

Éviter une DSL textuelle complexe au départ. Une structure JSON validée côté API est plus simple à versionner.

## 4. Anchor candidates

Pour éviter de tester chaque candle inutilement, un contexte peut déclarer un event principal comme source d'anchors.

Exemple :

```text
anchor source = ema_cross_up
filters = RSI 50..60 + pattern confirmed recently
```

## 5. Sequence

Une séquence contient des étapes ordonnées.

Exemple :

```text
Step A: rsi_crosses_above_50
Step B: ema_cross_up within 5 candles after A
Step C: pattern_confirmation within 8 candles after B
Anchor: C
```

La notion `within N candles` est préférable à une durée absolue pour garder une sémantique naturelle par timeframe.

## 6. Ambiguïtés à résoudre explicitement

### Plusieurs B possibles après un A

Le moteur doit définir une politique, par exemple : première occurrence compatible par défaut.

### Chevauchement de séquences

Deux séquences peuvent partager des événements. Ce n'est pas automatiquement un doublon. Les règles de déduplication doivent porter sur l'identité complète de l'occurrence.

### Même anchor final

Plusieurs chemins peuvent mener au même anchor. L'API doit pouvoir soit conserver les chemins distincts, soit dédupliquer par anchor selon l'analyse demandée. Le mode choisi doit être explicite.

## 7. Résultat de résolution

Une occurrence doit retourner au minimum :

- `anchor_time` ;
- conditions satisfaites ;
- ids des events/pattern transitions impliqués ;
- valeurs d'indicateurs utiles ;
- provenance de la requête ;
- éventuellement le chemin complet de séquence.

## 8. Reproductibilité

Une requête analytique sauvegardée doit pouvoir conserver :

- structure de contexte/séquence ;
- versions des définitions utilisées ;
- timeframes ;
- plage historique ;
- date de calcul.

La sauvegarde de requêtes est utile mais peut attendre P9.
