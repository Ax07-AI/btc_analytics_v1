# P7D — Workbench UX polish

Périmètre : **frontend uniquement**.

## Objectif

Stabiliser le workbench chart-first avant P8 sans modifier les contrats analytiques :

- sidebars gauche/droite redimensionnables sur desktop ;
- panneau inférieur redimensionnable verticalement ;
- repli/déploiement indépendant des trois zones ;
- préférences persistées dans `localStorage` ;
- raccourcis clavier ;
- reset rapide de la disposition ;
- comportement responsive existant conservé.

## Application

Extraire le ZIP à la racine du projet, puis :

```powershell
make frontend-check
```

Ensuite :

```powershell
make backend-dev
```

et dans un second terminal :

```powershell
make frontend-dev
```

## Smoke test desktop

1. Faire glisser la bordure droite de la sidebar gauche.
2. Faire glisser la bordure gauche de la sidebar droite.
3. Faire glisser la bordure haute du panneau inférieur.
4. Replier/déployer chaque zone.
5. Recharger la page : la disposition doit être restaurée.
6. Vérifier les raccourcis :
   - `Alt+1` : sidebar gauche ;
   - `Alt+2` : sidebar droite ;
   - `Alt+3` : panneau inférieur ;
   - `Alt+0` : disposition par défaut.
7. Lancer une Forward Analysis : le panneau inférieur doit se déployer automatiquement pour afficher les résultats.
8. Charger une révision / cliquer sur une occurrence : le chart et les workflows P6/P7 doivent rester inchangés.

## Garde-fous

- aucune route API modifiée ;
- aucun calcul analytique modifié ;
- aucun fichier backend ;
- aucun package frontend ajouté ;
- `localStorage` ne contient que des préférences de disposition UI.
