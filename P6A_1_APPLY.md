# P6A.1 — Correctif mypy contextes / séquences

Ce patch corrige les erreurs mypy causées par la réutilisation de variables de types différents dans les résolveurs P6A.

Fichiers modifiés uniquement :

- `backend/app/contexts/service.py`
- `backend/app/sequences/service.py`

Aucune migration, aucun frontend, aucun changement de logique métier.

## Application

Extraire le contenu du ZIP à la racine du dépôt en acceptant le remplacement des deux fichiers.

Puis lancer :

```powershell
make backend-check
```

Les corrections séparent explicitement les variables SQLAlchemy et les collections d'objets `TechnicalEvent` / `PatternTransition` / `ChartPattern` afin que mypy puisse conserver les types exacts.
