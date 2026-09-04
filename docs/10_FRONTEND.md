# Frontend Next.js

## 1. Objectif UX

Permettre de passer naturellement de l'observation visuelle à l'analyse historique.

## 2. Navigation proposée

### Market

Écran principal de chart.

Composants :

- symbole fixe BTCUSDC en V1 ;
- sélecteur timeframe ;
- sélecteur/plage temporelle ;
- chandeliers ;
- volume ;
- indicateurs activables ;
- events activables ;
- patterns activables ;
- panneau d'inspection de la candle/marker sélectionné.

### Explore

Builder de contexte/séquence.

Objectif : construire une question analytique sans SQL.

### Analysis

Résultats d'une requête :

- nombre d'occurrences ;
- période couverte ;
- résumé des conditions ;
- statistiques par horizon ;
- distributions ;
- liste paginée des occurrences ;
- bouton « voir sur le chart ».

## 3. Chart

La bibliothèque choisie doit supporter :

- chandeliers ;
- séries overlay ;
- plusieurs panels si nécessaire ;
- markers ;
- primitives/lignes ou mécanisme suffisant pour dessiner les patterns ;
- navigation vers un timestamp ;
- bonne performance sur quelques milliers de points visibles.

Le choix est figé par `ADR-0007` : **TradingView Lightweight Charts™**.

Intégration V1 :

- chandeliers et volume via les séries de la bibliothèque ;
- overlays d'indicateurs via séries backend → frontend ;
- events via series markers ;
- figures chartistes via primitives/séries/annotations sans modifier le modèle métier ;
- `attributionLogo` conservé pour respecter l'attribution TradingView.

Le contrat HTTP reste indépendant de la bibliothèque afin de ne pas coupler FastAPI à un format de rendu.

## 4. Chargement de données

Ne pas charger l'historique complet 1m dans le navigateur.

Le frontend demande une fenêtre visible ou une plage raisonnable au backend et recharge lors de la navigation si nécessaire.

## 5. Markers

Un marker doit afficher au hover/clic :

- type d'event ;
- heure ;
- paramètres ;
- valeurs d'evidence essentielles ;
- version du détecteur si utile pour debug.

## 6. Patterns

Un pattern peut afficher :

- pivots ;
- segments ;
- statut ;
- timestamp de confirmation ;
- transition sélectionnée.

Le chart doit distinguer visuellement une figure en formation d'une figure confirmée si la V1 expose les deux.

## 7. Builder de contexte

Première version volontairement guidée :

1. choisir un anchor principal ;
2. ajouter une condition d'indicateur ;
3. ajouter une condition pattern ;
4. choisir la plage historique ;
5. résoudre ;
6. lancer forward analysis.

Les séquences viennent ensuite.

## 8. Analyse

Pour chaque horizon :

- sample size ;
- return médian/moyen ;
- quantiles ;
- part positive/négative ;
- excursions ;
- first-hit si configuré.

Toujours montrer le nombre d'occurrences à proximité des statistiques.

## 9. Deep link interne

Une occurrence doit pouvoir ouvrir :

```text
/market?timeframe=1h&anchor=<timestamp>
```

La syntaxe exacte reste à définir, mais la navigation d'analyse vers chart est une exigence produit.

## 10. Responsabilités

Le frontend :

- compose des requêtes ;
- affiche ;
- filtre visuellement ;
- gère l'état UI.

Le backend :

- calcule les indicateurs ;
- détecte events/patterns ;
- résout contextes/séquences ;
- calcule outcomes/statistiques canoniques.
