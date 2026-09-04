# Frontend

Next.js + TypeScript. Le choix de chart est figé sur **TradingView Lightweight Charts™ 5.2.1**.

P1 ne charge encore aucune donnée Binance : le composant chart sert uniquement de frontière d'intégration.

```bash
npm install
npm run dev
npm run lint
npm run typecheck
npm run build
```

La configuration API vient de `NEXT_PUBLIC_API_BASE_URL`.
