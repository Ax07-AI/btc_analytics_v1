# Indicateurs

## 1. Rôle

Les indicateurs transforment les bougies historiques en séries numériques déterministes.

Ils **ne prennent aucune décision** et ne produisent pas directement de sémantique d'achat/vente.

## 2. Registre

Chaque indicateur doit être déclaré dans un registre avec :

- `key` stable ;
- nom lisible ;
- paramètres par défaut ;
- schéma de paramètres ;
- composants de sortie ;
- version de calcul ;
- nombre minimal de points ou politique de warm-up.

## 3. Candidats V1

À confirmer avant P4 :

- EMA ;
- SMA ;
- RSI ;
- ATR ;
- MACD.

Le système doit supporter plusieurs instances paramétrées, par exemple EMA20 et EMA50.

## 4. Warm-up

Une valeur indisponible pendant le warm-up reste `null`/absente selon le contrat choisi. Elle ne doit jamais être remplacée arbitrairement par zéro.

Les events dépendant d'un indicateur ne peuvent apparaître avant que toutes leurs entrées soient valides.

## 5. Versioning

Le même nom avec un algorithme modifié doit recevoir une nouvelle version de définition.

Une valeur doit pouvoir être reliée à :

- la définition ;
- ses paramètres ;
- sa version ;
- la candle concernée.

## 6. Calcul incrémental

Le système doit pouvoir calculer uniquement les nouvelles valeurs lorsque l'algorithme le permet, mais la correction prime sur l'optimisation.

Si une définition change, un recalcul historique versionné ou un remplacement contrôlé doit être possible.

## 7. Validation

Chaque indicateur possède :

- tests unitaires sur séries simples ;
- comparaison à des valeurs de référence choisies ;
- tests de bord ;
- test de déterminisme ;
- test de causalité par troncature de série.

### Test de causalité par troncature

Si on calcule un indicateur sur les candles `0..T`, la valeur à T doit être identique à celle obtenue sur `0..T+N` pour tout indicateur causal standard.

## 8. Exposition API

Le frontend doit demander les séries par :

- symbole ;
- timeframe ;
- plage ;
- clé d'indicateur ;
- paramètres/version si plusieurs variantes existent.

## 9. Affichage

Deux modes :

- overlay sur le prix : EMA, SMA ;
- panel séparé : RSI, MACD, ATR selon choix UX.

Le frontend ne doit pas recalculer une version « visuelle » différente de la valeur canonique backend.
