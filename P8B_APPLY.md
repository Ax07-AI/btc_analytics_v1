# P8B — Pattern Calibration Frontend — application et validation

Prérequis : dépôt propre sur le jalon validé :

```text
323c0fb (tag: p8a-pattern-calibration-backend)
```

## Application

Extraire cet overlay à la racine de `btc_analytics_bootstrap` en conservant l'arborescence.

Aucun fichier backend, aucune migration et aucune dépendance npm ne sont ajoutés.

## Préparation des données

P8B nécessite un snapshot P8A pour le timeframe inspecté :

```powershell
make patterns-build TIMEFRAME=1d
make zigzag-build TIMEFRAME=1d
make patterns-calibrate TIMEFRAME=1d
```

## Validation automatisée

```powershell
make frontend-check
```

Attendu : ESLint, TypeScript et Next build PASS.

## Smoke test

Démarrer :

```powershell
make backend-dev
```

Puis dans un autre terminal :

```powershell
make frontend-dev
```

Sur `http://localhost:3000` :

1. ouvrir `Calibration` dans le panneau inférieur ;
2. vérifier le snapshot `p8.v1`, `p5.v2`, `p7c.v1` ;
3. sur le snapshot 1d validé P8A, vérifier `1327 / 161` pour P5 et `775 / 99` pour ZigZag ;
4. tester source P5 puis ZigZag ;
5. tester Rejetés puis Acceptés ;
6. tester une famille `double`, `head_shoulders`, `geometry` ;
7. sélectionner un candidat : le détail doit s'afficher sans modifier la fenêtre visible du chart ;
8. cliquer `Voir sur le chart` : la période historique doit être chargée si nécessaire sans supprimer les données déjà présentes, puis le chart doit se centrer ;
9. vérifier points, `confirmed_at`, `detected_at`, métriques et raisons de rejet ;
10. vérifier un candidat P5 accepté avec `retained_in_p5_registry=false` si disponible ;
11. quitter l'inspection et vérifier la disparition de l'overlay ;
12. vérifier ensuite focus P5, ZigZag et navigation d'occurrence P7B.

Ne pas commit/tag avant validation visuelle.

Tag prévu après validation :

```text
p8b-pattern-calibration-frontend
```
