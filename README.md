# BTC Analytics

Application locale d'analyse technique du BTC, conçue pour **observer, détecter, contextualiser et mesurer ce qui se produit après des événements de marché**.

> État actuel : **P2 — Market Data Binance**. Le backend sait backfiller, synchroniser, contrôler et réparer les gaps de bougies Binance Spot `BTCUSDC`. Les indicateurs/events/patterns restent volontairement absents.

## Vision

La chaîne fonctionnelle cible est :

```text
BINANCE → MARKET DATA → INDICATORS → EVENTS → PATTERNS
                                      ↓          ↓
                                   CONTEXTS / SEQUENCES
                                           ↓
                                  FORWARD PRICE ANALYSIS
                                           ↓
                                  FASTAPI → NEXT.JS
```

Le projet ne prend aucune décision de trading. Il ne simule ni ordre, ni position, ni portefeuille.

## Ce que le projet doit permettre

- récupérer l'historique complet des bougies BTCUSDC depuis Binance sur plusieurs timeframes ;
- maintenir cet historique à jour ;
- calculer des indicateurs techniques déterministes ;
- détecter des événements techniques ponctuels, par exemple un croisement de moyennes mobiles ;
- détecter et suivre des figures chartistes ;
- afficher les événements et figures sous forme de markers/annotations sur le graphique ;
- composer des contextes : événement + valeurs d'indicateurs + figure + conditions temporelles ;
- composer des suites d'événements ordonnées dans le temps ;
- mesurer objectivement la trajectoire du prix après un événement, un contexte ou une séquence ;
- explorer les résultats dans une interface Next.js.

## Hors périmètre

Sont explicitement exclus du projet actuel :

- stratégie de trading ;
- signal d'achat ou de vente ;
- backtest ;
- gestion de position ;
- PnL, frais, slippage ou exécution ;
- scanner multi-actifs ;
- optimisation de paramètres orientée performance ;
- machine learning ;
- dataset ML ;
- prédiction automatique du prix.

## Stack cible

- **Backend** : Python + FastAPI
- **Frontend** : Next.js + TypeScript
- **Gestionnaire frontend** : pnpm
- **UI** : shadcn/ui
- **Base de données** : PostgreSQL
- **Source de marché** : Binance Spot, paire BTCUSDC
- **Visualisation** : TradingView Lightweight Charts™ 5.2.1
- **Horodatage canonique** : UTC

Les dépendances frontend sont installées exclusivement avec `pnpm`. `npm install` et `yarn` ne doivent pas générer de lockfile dans le dépôt. shadcn/ui fournit les primitives UI ; TradingView Lightweight Charts™ reste le moteur de chart.

## Documentation

Lire les documents dans cet ordre :

1. [`PROJECT.md`](PROJECT.md) — objectif, périmètre et principes.
2. [`CURRENT_STATE.md`](CURRENT_STATE.md) — état réel du projet et prochain travail autorisé.
3. [`ROADMAP.md`](ROADMAP.md) — phases de réalisation.
4. [`ARCHITECTURE.md`](ARCHITECTURE.md) — architecture cible et responsabilités.
5. [`docs/00_REQUIREMENTS.md`](docs/00_REQUIREMENTS.md) — exigences fonctionnelles et non fonctionnelles.
6. [`docs/01_DOMAIN_MODEL.md`](docs/01_DOMAIN_MODEL.md) — vocabulaire métier canonique.
7. [`docs/02_MARKET_DATA.md`](docs/02_MARKET_DATA.md) — acquisition et intégrité des bougies.
8. [`docs/03_INDICATORS.md`](docs/03_INDICATORS.md) — calcul des indicateurs.
9. [`docs/04_EVENTS_AND_MARKERS.md`](docs/04_EVENTS_AND_MARKERS.md) — événements techniques et rendu UI.
10. [`docs/05_CHART_PATTERNS.md`](docs/05_CHART_PATTERNS.md) — figures chartistes et transitions d'état.
11. [`docs/06_CONTEXTS_AND_SEQUENCES.md`](docs/06_CONTEXTS_AND_SEQUENCES.md) — combinaison de conditions et séquences.
12. [`docs/07_FORWARD_ANALYSIS.md`](docs/07_FORWARD_ANALYSIS.md) — mesure de ce qui arrive après.
13. [`docs/08_STORAGE_MODEL.md`](docs/08_STORAGE_MODEL.md) — modèle de stockage logique.
14. [`docs/09_API_CONTRACT.md`](docs/09_API_CONTRACT.md) — contrat HTTP cible.
15. [`docs/10_FRONTEND.md`](docs/10_FRONTEND.md) — écrans et interactions.
16. [`docs/11_TESTING_QUALITY.md`](docs/11_TESTING_QUALITY.md) — tests, causalité et qualité.
17. [`docs/12_DEVELOPMENT_WORKFLOW.md`](docs/12_DEVELOPMENT_WORKFLOW.md) — workflow de développement.
18. [`AI_INSTRUCTIONS.md`](AI_INSTRUCTIONS.md) — règles de travail pour une IA intervenant sur le dépôt.
19. [`docs/GLOSSARY.md`](docs/GLOSSARY.md) — définitions canoniques.
20. [`docs/16_OPEN_QUESTIONS.md`](docs/16_OPEN_QUESTIONS.md) — choix explicitement non tranchés.
21. [`docs/adr/ADR-0008-pnpm-shadcn-ui.md`](docs/adr/ADR-0008-pnpm-shadcn-ui.md) — pnpm et shadcn/ui pour le frontend.
22. [`docs/adr/ADR-0009-binance-market-data-ingestion.md`](docs/adr/ADR-0009-binance-market-data-ingestion.md) — ingestion Binance P2.

## Principe directeur

**Observer → détecter → contextualiser → mesurer l'après.**

Toute fonctionnalité qui introduit une notion de décision de trading doit être considérée hors périmètre tant qu'une décision explicite ne modifie pas ce document et les ADR correspondants.

## Démarrage local

```bash
cp .env.example .env
make db-up
make backend-install
make migrate
make frontend-install
```

Le frontend shadcn/ui étant déjà initialisé sur la machine de développement, ne relancer `make frontend-ui-init` que si nécessaire sur une copie neuve.

Puis :

```bash
make backend-dev
make frontend-dev
```

### Validation P2 recommandée

Commencer par un timeframe léger :

```bash
make market-backfill TIMEFRAME=1d
```

Puis vérifier :

- `GET http://localhost:8000/api/v1/market/timeframes`
- `GET http://localhost:8000/api/v1/market/candles?timeframe=1d&limit=20`
- `GET http://localhost:8000/api/v1/market/gaps?timeframe=1d`

Après validation :

```bash
make market-backfill-all
```

Commandes de maintenance :

```bash
make market-sync-all
make market-repair TIMEFRAME=1h
```

Le frontend n'affiche pas encore ces bougies : leur branchement à TradingView Lightweight Charts™ appartient à P3.


## Windows / GNU Make

Le `Makefile` est compatible avec Windows (`cmd.exe`) ainsi qu’avec Linux/macOS (`/bin/sh`).
Sous Windows, GNU Make doit être présent dans le `PATH`. Avec GnuWin32, le chemin habituel est `C:\Program Files (x86)\GnuWin32\bin`.

Vérification :

```powershell
make --version
```

## P2.2 — continuité historique BTCUSDC

Le trou structurel BTCUSDC de fin septembre 2022 à mars 2023 peut être rempli par un proxy Binance `BTCBUSD` explicitement marqué comme synthétique :

```bash
make market-fill-continuity TIMEFRAME=1d
make market-fill-continuity-all
```

Les bougies natives restent prioritaires. L’API expose `provenance`, `source_symbol`, ainsi que les compteurs native/synthetic.

