# Instructions pour l'IA

Ce dépôt est prévu pour être développé avec l'aide d'IA. Ce document définit le protocole attendu.

## 1. Documents à lire avant de travailler

Toujours lire :

1. `PROJECT.md`
2. `CURRENT_STATE.md`
3. `ROADMAP.md`
4. `ARCHITECTURE.md`
5. le ou les documents `docs/*` correspondant à la tâche
6. `docs/DECISIONS.md`

Ne jamais se baser uniquement sur une conversation passée si le dépôt indique autre chose.

## 2. Source de vérité

Ordre de priorité en cas de conflit :

1. décision humaine explicite la plus récente ;
2. ADR accepté ;
3. `PROJECT.md` ;
4. `CURRENT_STATE.md` pour l'état opérationnel ;
5. documents métier ;
6. code existant ;
7. hypothèse de l'IA.

Un conflit entre documentation et code doit être signalé et résolu, pas masqué.

## 3. Scope guard

L'IA ne doit pas introduire spontanément :

- stratégie ;
- signal achat/vente ;
- backtest ;
- scanner ;
- portefeuille ;
- PnL ;
- ML ;
- prédiction de prix.

Si une tâche semble nécessiter un de ces concepts, arrêter l'expansion du design et proposer une solution analytique compatible avec le périmètre.

## 4. Causalité obligatoire

Avant de valider un calcul, poser la question :

> Est-ce que cette information était réellement disponible au timestamp de l'événement ?

Si non, elle appartient exclusivement à `forward_analysis`.

Les tests de causalité sont obligatoires pour :

- indicateurs ;
- événements ;
- pivots ;
- patterns ;
- contextes ;
- séquences.

Pour toute modification de pivots ou figures chartistes, lire obligatoirement `docs/CHART_PATTERN_METHODOLOGY.md`. Une modification de définition/paramètre canonique doit incrémenter la `registry_version` et être documentée.

## 5. Une tâche = un objectif limité

Éviter les refactors opportunistes. Chaque intervention doit :

- annoncer son objectif ;
- modifier le minimum cohérent ;
- ajouter/adapter les tests ;
- mettre à jour la documentation concernée ;
- mettre `CURRENT_STATE.md` à jour si l'état du projet change.

## 6. Pas d'abstraction prématurée

Ne pas créer de framework générique pour un besoin hypothétique. BTCUSDC est le scope V1. La généralisation doit être peu coûteuse ou justifiée par un besoin réel.

## 7. Nommage canonique

Utiliser :

- `candle`
- `indicator`
- `event`
- `pattern`
- `pattern_transition`
- `context`
- `sequence`
- `anchor`
- `forward_outcome`
- `marker` uniquement pour l'UI

Éviter `signal` sauf pour parler d'une série mathématique au sens générique et sans sémantique de trading.

## 8. Décisions

Une décision qui modifie un contrat important doit :

- être ajoutée à `docs/DECISIONS.md` ;
- recevoir un ADR si elle a une conséquence architecturale durable ;
- être reflétée dans `CURRENT_STATE.md` si elle change la phase ou le prochain travail.

## 9. Fin de session

Avant de considérer une tâche terminée :

- tests pertinents passés ;
- aucun TODO critique silencieux ;
- documentation cohérente ;
- `CURRENT_STATE.md` mis à jour ;
- prochaine étape explicite.

## 10. Ne pas réécrire l'histoire

Si une implémentation est rejetée ou remplacée, conserver la raison dans les décisions ou l'historique Git. Ne pas présenter une hypothèse comme si elle avait toujours été le design retenu.

## Frontend — règles obligatoires

- Utiliser `pnpm` exclusivement pour les dépendances et scripts frontend.
- Ne pas créer de `package-lock.json` ni `yarn.lock`.
- Utiliser shadcn/ui pour les primitives et composants d'interface lorsque pertinent.
- Réserver TradingView Lightweight Charts™ au rendu du chart et de ses annotations.
- Ne pas recalculer les indicateurs métier dans le frontend.
