# ADR-0008 — pnpm et shadcn/ui pour le frontend

- **Statut** : Acceptée
- **Date** : 2026-09-04

## Contexte

Le frontend V1 utilise Next.js + TypeScript. Avant de poursuivre le bootstrap, le projet doit fixer un gestionnaire de paquets unique et un système de composants UI afin d'éviter des choix divergents entre développeurs ou sessions IA.

## Décision

1. **pnpm** est l'unique gestionnaire de paquets frontend.
2. Le lockfile canonique est `pnpm-lock.yaml`. `package-lock.json` et `yarn.lock` ne doivent pas être ajoutés.
3. **shadcn/ui** est le système de composants UI V1.
4. Les composants shadcn sont intégrés dans le code du projet et peuvent être adaptés localement ; on ne crée pas une seconde bibliothèque de primitives concurrente.
5. **TradingView Lightweight Charts™** reste le moteur de chart. shadcn/ui sert à l'interface autour du chart, pas à remplacer le chart.
6. Le backend et ses contrats métier restent indépendants de shadcn/ui et de TradingView.

## Conséquences

- toutes les commandes frontend utilisent `pnpm` ;
- les scripts `make frontend-*` délèguent à `pnpm` ;
- les nouvelles interfaces privilégient les composants shadcn adaptés avant de créer des composants génériques maison ;
- la configuration shadcn est initialisée dans `frontend/` pendant P1 ;
- les styles spécifiques au chart restent localisés autour de l'intégration TradingView.

## Commandes de référence

```bash
cd frontend
pnpm install
pnpm dlx shadcn@latest init
pnpm dlx shadcn@latest add button card select tabs badge
```

Le choix exact des composants ajoutés dépend des besoins de chaque écran ; il ne faut pas installer toute la bibliothèque par anticipation.

## Références

- <https://pnpm.io/>
- <https://ui.shadcn.com/docs/installation/next>
- <https://ui.shadcn.com/docs/cli>
