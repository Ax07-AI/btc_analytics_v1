# P7B — Context Explorer Frontend

## Périmètre

Frontend uniquement. Aucun fichier `backend/`, aucune migration.

## Application

Extraire le ZIP à la racine du projet sur le tag `p7a-context-explorer-backend`.

Puis :

```powershell
make frontend-check
```

Si tout est vert :

```powershell
make backend-dev
```

Dans un second terminal :

```powershell
make frontend-dev
```

## Smoke tests

### 1. Forward Analysis + provenance

Sur `1d`, contexte :

- anchor `ema_20_cross_50_up`
- RSI14 entre 50 et 60
- horizons `1,3,5,10,20`
- first-hit `2 / 2`

Avec `Toutes`, attendu sur les données déjà validées : `n = 5`.

Avec `Native uniquement`, attendu : `n = 4` (l'anchor proxy du 2022-11-01 est exclu).

### 2. Sauvegarder un run

- laisser « Persister le résumé du run » activé ;
- exécuter le contexte ;
- dans Context Explorer, cliquer `Actualiser runs` ;
- `Préparer` le run récent ;
- donner un nom ;
- `Créer une définition`.

La définition doit apparaître en `r1`.

### 3. Charger une révision dans le builder

- sélectionner la définition ;
- sélectionner `r1` ;
- cliquer `Charger dans le builder`.

Le panneau Forward Analysis doit se recharger avec :

- le bon mode contexte/séquence ;
- conditions exactes ;
- horizons ;
- seuils first-hit ;
- filtre de provenance ;
- bandeau `Révision chargée`.

`Nouveau brouillon` doit restaurer le preset P6B.

### 4. Nouvelle révision depuis un run

- modifier le builder (par exemple RSI 55–65) ;
- exécuter avec persistance ;
- `Actualiser runs` ;
- préparer ce nouveau run ;
- garder la définition cible sélectionnée ;
- cliquer `Nouvelle révision de ...`.

Attendu : `current_revision` augmente et la nouvelle révision apparaît dans l'historique.

### 5. Replay et navigation chart

- sélectionner une révision ;
- `Exécuter cette révision` ;
- dans le tableau d'occurrences, cliquer `Voir`.

Attendu : le workspace recharge une fenêtre historique autour de l'anchor et le chart se centre sur cette occurrence.

### 6. Duplication / archivage

- `Dupliquer` une révision ;
- vérifier la nouvelle définition r1 et sa filiation ;
- `Archiver`, puis passer le filtre bibliothèque sur `Archivées` ;
- `Réactiver` doit la remettre dans `Actives`.

### 7. Comparaison

- cocher 2 à 8 runs ;
- cliquer `Comparer` ;
- changer H1/H3/H5/H10/H20 ;
- vérifier moyenne, médiane, P25/P75, excursions, complet/censuré et first-hit ;
- si les runs ont des versions/provenances différentes, un warning doit être visible.

## Validation avant tag

```powershell
make frontend-check
```

Puis seulement après smoke tests :

```powershell
git add .
git commit -m "feat: add context explorer frontend"
git tag p7b-context-explorer-frontend
```
