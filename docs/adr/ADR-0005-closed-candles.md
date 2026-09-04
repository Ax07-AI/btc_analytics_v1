# ADR-0005 — Événements persistés sur bougies closes

- **Statut** : Accepté

## Contexte

Une bougie ouverte peut changer avant sa clôture. Persister des événements sur cette bougie rendrait l'historique instable.

## Décision

Les événements analytiques persistés et confirmations de pattern V1 sont produits sur des informations closes/confirmées.

Une bougie ouverte peut être affichée séparément comme information temporaire.

## Conséquences

- historique stable ;
- comportement plus facile à reproduire ;
- légère latence naturelle jusqu'à clôture du timeframe.
