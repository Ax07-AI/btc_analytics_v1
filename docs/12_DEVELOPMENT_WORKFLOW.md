# Workflow de développement

## 1. Documentation-first

Avant un nouveau domaine :

1. préciser le comportement dans `docs/` ;
2. enregistrer les décisions structurantes ;
3. définir les tests attendus ;
4. implémenter ;
5. mettre la documentation en conformité avec le résultat réel.

## 2. Branches / commits

La politique Git finale dépendra de l'environnement, mais les commits doivent rester petits et descriptifs.

Exemples de scopes :

- `market-data`
- `indicators`
- `events`
- `patterns`
- `analysis`
- `frontend`
- `docs`

## 3. Ordre de travail recommandé par feature

1. contrat / modèle ;
2. persistence si nécessaire ;
3. logique métier pure ;
4. tests ;
5. service/use case ;
6. API ;
7. frontend ;
8. documentation ;
9. mise à jour current state.

## 4. Configuration

- secrets hors Git ;
- `.env.example` à créer en P1 ;
- aucun secret Binance n'est requis pour les endpoints publics de klines si l'implémentation retenue le permet ;
- toute nouvelle variable doit être documentée.

## 5. Migrations

Le schéma PostgreSQL change uniquement par migrations versionnées.

Une migration doit être testable sur :

- base vide ;
- base à la version précédente.

## 6. Logs

Les traitements de données doivent produire des logs utiles :

- symbol/timeframe ;
- range ;
- nombre lu/écrit ;
- durée ;
- gaps/erreurs ;
- version de calcul pour dérivés si pertinent.

## 7. Erreurs

Ne pas masquer :

- gap Binance ;
- timeout ;
- donnée invalide ;
- définition inconnue ;
- contexte impossible ;
- horizon insuffisant.

Les erreurs de données et les erreurs utilisateur doivent être distinguées.

## 8. Recalcul

Un changement de version d'indicateur/event/pattern peut rendre les dérivés précédents obsolètes.

Le projet doit favoriser des commandes explicites de rebuild par domaine plutôt que des corrections ad hoc en SQL.

## 9. Revue

Toute revue doit chercher en particulier :

- lookahead ;
- mauvais anchor ;
- confusion timestamp du motif / timestamp de connaissance ;
- duplication de logique frontend/backend ;
- concepts de trading introduits par glissement ;
- dépendances prématurées.
