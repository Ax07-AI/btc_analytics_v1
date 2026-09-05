# Context Explorer backend

P7A ajoute une couche de workflow au-dessus de P6 sans modifier la causalité analytique.

Responsabilités :

- sauvegarder des définitions `context` ou `sequence` ;
- créer des révisions immuables ;
- dupliquer une révision avec filiation ;
- archiver sans supprimer l'historique ;
- exécuter exactement une révision sauvegardée ;
- lier un `analysis_run` à sa définition/révision ;
- filtrer les anchors par provenance (`all`, `native_only`, `synthetic_only`) ;
- lister et comparer des runs persistés sur leurs horizons communs.

Une définition n'est pas un résultat et un run n'est pas une définition. Le premier est un contrat réutilisable ; le second est une exécution immuable.
