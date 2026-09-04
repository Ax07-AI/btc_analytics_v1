# Questions ouvertes

Ce document liste uniquement les choix non encore tranchés. Une IA ne doit pas convertir automatiquement une question ouverte en décision permanente.

## Q-003 — Liste exacte d'indicateurs V1

Candidats : EMA, SMA, RSI, ATR, MACD.

À décider avant P4 avec paramètres canoniques initiaux.

## Q-004 — Premier jeu d'events

Candidats : EMA cross, RSI threshold transitions, MACD cross, N-period high/low break.

À figer avant P5.

## Q-005 — Définition des pivots

Décider :

- algorithme exact ;
- paramètres ;
- logique `known_at` ;
- traitement des égalités ;
- stabilité des pivots confirmés.

À trancher avant P6.

## Q-006 — Patterns V1

La liste finale doit être petite et déterministe. Candidats : double top/bottom, triangles, H&S/inverse.

À trancher avant P6.

## Q-007 — Calcul à la demande vs pré-calcul des forward outcomes

Design initial : calcul à la demande, sans persister toutes les combinaisons.

À réévaluer seulement si P8 montre un coût trop élevé.

## Q-008 — Actualisation des bougies

Choisir entre :

- synchronisation manuelle déclenchée depuis l'application ;
- tâche périodique locale ;
- combinaison des deux.

Pas besoin de WebSocket tant que le besoin de quasi-temps-réel n'est pas démontré.

## Q-009 — Sauvegarde des analyses

Déterminer en P9 si l'utilisateur doit sauvegarder des requêtes nommées et des snapshots d'analyse, ou si une définition dans l'URL/état local suffit initialement.

## Processus de fermeture d'une question

Lorsqu'une question est tranchée :

1. ajouter la décision dans `docs/DECISIONS.md` ;
2. créer un ADR si le choix est architectural ;
3. mettre à jour le document métier concerné ;
4. retirer ou marquer cette question comme résolue ;
5. mettre à jour `CURRENT_STATE.md` si cela change le prochain travail.
