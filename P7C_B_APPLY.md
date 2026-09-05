# P7C-B — ZigZag Frontend

## Périmètre

Frontend uniquement. Aucun fichier backend, aucune migration, aucune modification P5.

## Pré-requis

- P7C-A appliqué et migré (`0009_zigzag`) ;
- ZigZag construit au moins pour le timeframe testé, par exemple :

```powershell
make zigzag-build TIMEFRAME=1d
```

- layout chart-first P7B.1 déjà présent.

## Application

Extraire le ZIP à la racine du projet en écrasant les fichiers existants.

Puis :

```powershell
make frontend-check
```

Si le check est vert :

```powershell
make backend-dev
```

Dans un second terminal :

```powershell
make frontend-dev
```

## Smoke test 1d

1. Ouvrir `Exploration → Indicateurs`.
2. Ouvrir `Structure · ZigZag`.
3. Vérifier le status canonique `ATR14 × 2.0` et les compteurs globaux (sur le build validé : 262 swings, 131 highs, 131 lows).
4. Activer `Afficher` : une ligne doit relier les swings sur le chart sans masquer les chandeliers.
5. Activer/désactiver `HH/HL/LH/LL` et `Pivots`.
6. Vérifier les derniers swings : `Pivot`, `Confirmé`, amplitude `%` et amplitude `ATR` doivent être visibles.
7. Changer de timeframe : si le ZigZag n'a pas encore été construit pour ce timeframe, le status doit rester à 0 sans casser le chart.
8. Revenir en `1d`, charger de l'historique plus ancien et vérifier que la ligne s'étend sans duplications.

## Causalité

Le point est dessiné à `pivot_time` pour la géométrie. Il ne doit jamais être interprété comme connu à cette date. `confirmed_at` reste la date de disponibilité causale.

Les labels HH/LH/HL/LL sont descriptifs côté UI et ne sont pas des events P4.

## Validation avant tag

```powershell
make frontend-check
```

Puis smoke test visuel. Ne taguer qu'après validation.
