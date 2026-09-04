# ADR-0007 — TradingView Lightweight Charts™ pour le chart V1

- **Statut** : Accepté
- **Date** : 2026-09-04

## Contexte

Le frontend doit afficher les chandeliers BTCUSDC, overlays d'indicateurs, markers d'events, transitions de patterns et géométries chartistes sans faire de calcul métier canonique côté navigateur.

Le projet est actuellement local/personnel. TradingView distingue notamment Lightweight Charts™ et Advanced Charts. Advanced Charts nécessite un accès à une distribution privée et ses conditions d'accès ne correspondent pas au périmètre local/personnel actuel. Lightweight Charts™ est distribuée comme bibliothèque open source et permet de fournir nos propres données.

## Décision

La V1 utilise **TradingView Lightweight Charts™**, intégrée via le package npm `lightweight-charts`.

La version initiale du bootstrap est `5.2.1`.

Le chart reste une couche de présentation :

- candles : données FastAPI canoniques ;
- indicateurs : séries calculées côté backend ;
- events : projetés en series markers ;
- patterns : projetés via primitives/séries/annotations adaptées ;
- aucune décision de trading n'est introduite.

L'attribution TradingView requise par la bibliothèque doit rester visible/conforme. Le bootstrap active `attributionLogo` et conserve également une attribution dans le footer.

## Conséquences

- le frontend doit être client-side pour l'initialisation du chart ;
- les contrats API restent indépendants de TradingView ;
- les objets métier ne doivent jamais stocker des structures spécifiques à la bibliothèque ;
- un adapter de rendu peut évoluer sans modifier events/patterns/outcomes ;
- si un jour un accès/licence Advanced Charts est explicitement obtenu, une migration pourra être évaluée par un nouvel ADR.

## Références

- https://tradingview.github.io/lightweight-charts/docs
- https://github.com/tradingview/lightweight-charts
- https://www.tradingview.com/free-charting-libraries/
