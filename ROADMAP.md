# Roadmap

La roadmap est volontairement séquentielle. Chaque phase doit laisser le projet dans un état cohérent et testable.

## P0 — Documentation & contrats

**Objectif** : définir le projet avant l'implémentation.

Livrables :

- vision et périmètre ;
- architecture ;
- modèle métier ;
- modèle de stockage ;
- contrats API ;
- comportement frontend ;
- causalité ;
- stratégie de tests ;
- conventions IA ;
- ADR initiaux ;
- `CURRENT_STATE.md`.

**Definition of Done** : aucun concept central n'est ambigu entre `candle`, `indicator`, `event`, `pattern`, `context`, `sequence` et `forward outcome`.

**État** : réalisée et utilisée comme contrat de départ.

---

## P1 — Bootstrap technique

**État** : en cours — squelette initial créé, validation locale complète à effectuer.

**Objectif** : créer un dépôt exécutable sans logique métier.

Livrables :

- application FastAPI minimale ;
- application Next.js minimale ;
- pnpm comme gestionnaire de paquets frontend ;
- shadcn/ui initialisé comme système de composants ;
- PostgreSQL local ;
- migrations ;
- configuration `.env` documentée ;
- health checks ;
- logging structuré minimal ;
- formatage/lint/type checking/tests ;
- commandes de développement simples.

**DoD** : frontend, backend et base démarrent localement ; l'API répond à un endpoint de santé ; pnpm est utilisé sans lockfile npm/yarn ; shadcn/ui est initialisé ; CI locale passe.

---

## P2 — Market Data Binance

**Statut** : implémentation livrée ; validation locale complète à effectuer.

**Objectif** : disposer d'une source de bougies canonique, complète et vérifiable.

Livrables :

- client Binance REST ;
- téléchargement historique paginé ;
- reprise sur interruption ;
- upsert idempotent ;
- contrôle des gaps et doublons ;
- synchronisation incrémentale ;
- endpoints de statut de couverture ;
- tests d'intégrité ;
- CLI `backfill` / `incremental` / `repair` ;
- API candles/timeframes/gaps/sync.

**DoD** : pour chaque timeframe activé, le système connaît le début, la fin, le nombre de bougies et les gaps éventuels.

---

## P3 — Visualisation des chandeliers

**Objectif** : valider visuellement les données avant les dérivés.

Livrables :

- page Market ;
- sélection timeframe ;
- chargement par plage ;
- chandelier ;
- volume ;
- navigation temporelle ;
- gestion propre des grandes plages.

**DoD** : une période arbitraire de BTCUSDC peut être inspectée de façon fluide et les timestamps correspondent aux données stockées.

---

## P4 — Indicateurs

**Objectif** : calculer des séries techniques canoniques.

Livrables :

- registre d'indicateurs ;
- version des définitions ;
- warm-up explicite ;
- calcul incrémental ;
- persistance ;
- API ;
- overlays/panels frontend ;
- jeux de référence de tests.

Candidats V1 : EMA, SMA, RSI, ATR, MACD. La liste exacte doit être figée avant implémentation de P4.

**DoD** : les valeurs sont déterministes, documentées et visualisables.

---

## P5 — Events & Markers

**Objectif** : transformer des conditions techniques ponctuelles en événements explicites.

Premiers candidats :

- croisement EMA rapide/lente haussier ;
- croisement EMA rapide/lente baissier ;
- RSI entre/sort de zones paramétrées ;
- MACD line/signal cross ;
- cassure d'un plus haut/bas sur fenêtre paramétrée.

Livrables :

- registre d'événements ;
- détecteurs versionnés ;
- persistance idempotente ;
- evidence/context minimal ;
- markers sur chart ;
- filtres UI.

**DoD** : chaque marker est retraçable jusqu'à une définition et aux valeurs qui l'ont produit.

---

## P6 — Figures chartistes

**Objectif** : détecter des structures de prix causales et explicables.

Livrables :

- pivots/swing points ;
- modèle d'instance de pattern ;
- transitions `forming`, `confirmed`, `invalidated`, `expired` si nécessaire ;
- géométrie sérialisée ;
- historique des transitions ;
- overlays frontend.

Candidats : double top/bottom, triangles, head & shoulders / inverse. La liste finale sera réduite à des patterns dont les règles peuvent être rendues suffisamment déterministes.

**DoD** : une confirmation historique peut être reconstruite sans utiliser de bougies futures dans sa décision.

---

## P7 — Contextes & séquences

**Objectif** : permettre la composition de conditions analytiques.

Livrables :

- DSL/structure JSON de contexte ;
- conditions sur indicateurs ;
- événements obligatoires/facultatifs ;
- pattern actif ou transition de pattern ;
- opérateurs AND/OR simples ;
- séquences ordonnées avec fenêtre maximale en nombre de bougies ;
- moteur de résolution d'occurrences ;
- UI de composition initiale.

**DoD** : une requête combinée renvoie une liste stable d'anchors historiques.

---

## P8 — Forward Price Analysis

**Objectif** : mesurer ce qui s'est produit après chaque anchor.

Livrables :

- horizons en nombre de bougies ;
- rendement close-to-close ;
- excursion haussière maximale ;
- excursion baissière maximale ;
- temps jusqu'au plus haut/bas ;
- first-hit de seuils paramétrés ;
- agrégations statistiques ;
- gestion des occurrences censurées en fin d'historique ;
- API d'analyse.

**DoD** : aucun outcome futur n'entre dans la sélection de l'occurrence qui l'a précédé.

---

## P9 — Explorateur analytique

**Objectif** : réunir le workflow utilisateur complet.

Livrables :

- builder de contexte/séquence ;
- nombre d'occurrences ;
- tableau des occurrences ;
- statistiques descriptives ;
- distributions ;
- passage d'une ligne de résultat au chart au timestamp concerné ;
- sauvegarde locale de requêtes analytiques si utile.

**DoD** : l'utilisateur peut poser une question analytique sans écrire de SQL.

---

## P10 — Hardening

**Objectif** : rendre la V1 fiable et maintenable.

Livrables :

- optimisation des requêtes ;
- pagination/caches si nécessaires ;
- migrations robustes ;
- métriques et logs ;
- sauvegarde/restauration locale ;
- documentation d'exploitation ;
- tests end-to-end ;
- audit de causalité ;
- audit de reproductibilité.

**DoD** : une installation neuve peut reconstruire les données et reproduire une analyse documentée.

## Règle d'évolution

Toute nouvelle idée doit être classée :

- nécessaire à la phase courante ;
- future mais compatible avec le périmètre ;
- hors périmètre.

Les idées de stratégie, backtest, scanner ou ML vont automatiquement dans **hors périmètre** tant que `PROJECT.md` n'est pas officiellement modifié.


## P2.2 — continuité historique BTCUSDC

- [x] classifier le trou structurel connu ;
- [x] ajouter la provenance candle ;
- [x] lire les archives historiques Binance Data Vision ;
- [x] vérifier les checksums ;
- [x] protéger les bougies natives contre tout overwrite synthétique ;
- [x] exposer la provenance par API ;
- [ ] valider localement `1d` puis les autres timeframes ;
- [ ] taguer `p2-market-data` après validation réelle.
