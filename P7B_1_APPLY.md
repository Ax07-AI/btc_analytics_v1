# P7B.1 — Chart-first Workbench

## But

Correctif UX frontend uniquement après validation fonctionnelle P7B.

Le graphique devient la surface principale permanente :

- sidebar gauche : marché, indicateurs, markers, figures chartistes ;
- centre : TradingView toujours visible ;
- sidebar droite : paramètres Forward Analysis ;
- panneau inférieur : Résultats, Occurrences, Bibliothèque / comparaison.

Aucun changement backend, API, migration ou logique analytique.

## Application

Extraire le ZIP à la racine du projet **après le lot P7B déjà appliqué**.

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

## Smoke test visuel

### 1. Chart permanent

Sur un écran desktop :

- le chart doit occuper la zone centrale haute ;
- scroller dans la sidebar gauche ne déplace pas le chart ;
- scroller dans la sidebar droite ne déplace pas le chart ;
- scroller dans le panneau inférieur ne déplace pas le chart.

### 2. Indicateurs / markers / patterns

Dans la sidebar gauche :

- activer/désactiver plusieurs indicateurs ;
- activer/désactiver les events ;
- filtrer les patterns et sélectionner une figure ;
- vérifier que le chart se met à jour sans perdre sa plage visible de façon inattendue.

### 3. Forward Analysis

Dans la sidebar droite, contexte 1d déjà validé :

- `ema_20_cross_50_up` ;
- RSI14 entre 50 et 60 ;
- horizons `1,3,5,10,20` ;
- first-hit `2 / 2` ;
- provenance `Toutes`.

Attendu : `n = 5`.

Le panneau inférieur doit basculer automatiquement sur **Résultats**.

### 4. Résultats / Occurrences

- onglet `Résultats` : n, moyenne, médiane, P25/P75, excursions, first-hit, censure, provenance ;
- onglet `Occurrences` : tableau occurrence par occurrence ;
- le changement d'horizon doit rester fonctionnel dans chaque vue.

### 5. Context Explorer

Ouvrir `Analyses sauvegardées / Runs` à gauche ou l'onglet `Bibliothèque / comparaison` en bas :

- bibliothèque et révisions accessibles ;
- charger une révision alimente la sidebar droite ;
- `Nouveau brouillon` réinitialise le builder ;
- replay et comparaison restent fonctionnels ;
- `Voir` sur une occurrence recentre le chart sans masquer l'explorer.

### 6. Responsive

Réduire la largeur de la fenêtre : les zones doivent se réempiler sans débordement horizontal critique et le chart doit rester le premier bloc fonctionnel.

## Validation avant commit/tag

```powershell
make frontend-check
```

Puis seulement après smoke tests :

```powershell
git add .
git commit -m "feat: add chart-first analytics workbench"
git tag p7b-context-explorer-frontend
```
