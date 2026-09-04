# ARCHIVE — Ancien PROJECT v4

> Document historique, **supersédé** par le nouveau `PROJECT.md`. Il ne définit plus le périmètre courant.

# Projet v4

## Objectif

`scanner_crypto_v4` est la cible long terme du projet : une plateforme locale de recherche quantitative crypto conçue pour structurer une chaîne cohérente, causale et reproductible :

```text
MARKET DATA → INDICATORS → MARKET REGIME → SIGNALS → STRATEGIES → BACKTEST → RESEARCH → ML DATASETS → ML EXPERIMENTS
```

La v4 consolide les acquis validés de v3. Elle ne repart pas de zéro : elle réorganise progressivement le projet afin de clarifier les responsabilités, réduire les redondances et stabiliser les contrats avant les futures évolutions.

## Finalités

Légende : [x] atteint ; [~] partiellement atteint / en cours ; [ ] non atteint.

- [~] acquérir, normaliser et conserver des données de marché traçables ;
- [x] calculer des indicateurs techniques canoniques sans leur faire prendre de décision de trading ;
- [x] caractériser l'état du marché au moyen de régimes explicables et causaux ;
- [x] produire des signaux structurés et réutilisables ;
- [x] construire des stratégies séparées des primitives qui les alimentent ;
- [x] backtester les stratégies de manière déterministe, reproductible et sans fuite temporelle ;
- [x] caractériser les hypothèses, signaux et contextes de recherche, et en conserver les résultats, y compris négatifs ou inconclusifs, avant la construction des datasets ML ;
- [~] étudier le chemin du prix après les événements — rendement, MFE, MAE, drawdown, temps au pic, excursion avant pullback et first-hit — sans confondre outcome futur et feature contemporaine ;
- [ ] caractériser causalement la structure de prix et les figures chartistes expérimentales, leurs états de formation/confirmation/échec et leur complémentarité avec les signaux ;
- [ ] étudier la force, l'âge, le contexte préalable, les répétitions et les modes d'échec des signaux plutôt que de réduire chaque événement à un booléen ;
- [ ] étudier les transitions de régime, compressions/expansions, séquences d'événements et contextes de marché conditionnels ;
- [~] enrichir progressivement Market Data avec activité, order flow, breadth, contexte dérivés et microstructure lorsque la disponibilité historique, la provenance et le coût le justifient ;
- [ ] produire à terme des datasets canoniques exploitables par des modèles ML, puis évaluer ces modèles dans des expériences contrôlées ;
- [x] permettre une validation visuelle des indicateurs, régimes et signaux dans l'interface MARKET.

## Principes

- **Migration contrôlée** : v4 est une consolidation de v3, pas une réécriture.
- **Responsabilité unique** : chaque couche possède un rôle clairement défini.
- **Source canonique** : chaque information structurante doit avoir une source documentaire identifiable.
- **Causalité** : les calculs destinés au backtest, à la recherche et au ML doivent respecter l'information disponible au moment considéré.
- **Reproductibilité** : configurations, identités, datasets et résultats doivent rester vérifiables.
- **Explicabilité** : un résultat important doit pouvoir être relié à ses entrées et à ses règles.
- **Mesurer avant de promouvoir** : une hypothèse ou une nouvelle stratégie reste expérimentale tant qu'elle n'est pas validée.
- **Contexte → événement → trajectoire** : Research doit pouvoir distinguer l'information disponible avant/au moment d'un événement de ce qui arrive après lui.
- **Préserver l'historique futur** : une donnée fournisseur à fenêtre glissante ou live-only peut devoir être collectée avant d'être utilisée afin de ne pas rendre les futures études impossibles.
- **ML en aval d'un gate explicite** : aucun dataset ML n'est ouvert tant que l'inventaire des features, labels, causalités, couvertures et versions retenues pour le Dataset V1 n'a pas reçu un verdict `DATASET_READY`.
- **Préserver les résultats négatifs** : un résultat rejeté ou inconclusif reste utile pour éviter de répéter la même expérience.

## Non-objectifs immédiats

À ce stade de la transition, les objectifs immédiats ne sont pas de :

- réécrire le code métier ;
- remplacer les composants v3 validés sans comparaison ;
- étendre le moteur canonique `Market Regime` au-delà de son contrat validé ;
- sélectionner une « meilleure stratégie » avant validation expérimentale ;
- lancer le ML avant stabilisation des couches et contrats en amont et avant le gate pré-ML `DATASET_READY`.
