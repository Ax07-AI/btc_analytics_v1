# P5B.1 — TypeScript metric tuple fix

Ce patch corrige uniquement l'inférence TypeScript de `patternMetricEntries` dans `frontend/src/lib/patterns/pattern-ui.ts`.

## Application

Extraire le contenu du ZIP à la racine du dépôt en remplaçant le fichier existant, puis exécuter :

```powershell
make frontend-check
```

Aucune modification backend, migration ou dépendance n'est nécessaire.
