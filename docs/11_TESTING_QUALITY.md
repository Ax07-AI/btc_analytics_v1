# Tests & Qualité

## 1. Principe

Le risque principal n'est pas seulement un bug classique : c'est une analyse qui paraît plausible mais utilise une information future ou mélange des définitions.

La causalité et la reproductibilité sont donc des propriétés testées.

## 2. Pyramid de tests

### Unit tests

- normalisation de bougie ;
- indicateurs ;
- détecteurs d'events ;
- pivots ;
- pattern transitions ;
- métriques forward ;
- parse/validation des contextes.

### Integration tests

- Binance pagination avec réponses simulées ;
- persistence + contraintes ;
- migration ;
- résolution de contextes sur fixtures ;
- API + DB.

### End-to-end

À partir de P9 :

- ouvrir Market ;
- afficher candles ;
- activer marker ;
- construire contexte ;
- lancer analyse ;
- ouvrir une occurrence sur le chart.

## 3. Tests de causalité

### Truncation test

Pour une série historique :

1. calculer jusqu'à T ;
2. calculer jusqu'à T+N ;
3. comparer tout résultat censé être connu à T.

Une divergence indique potentiellement un lookahead ou une définition de confirmation mal horodatée.

### Pattern known-at test

Un pivot/pattern utilisant des barres de confirmation à droite doit enregistrer la date à laquelle il devient connaissable.

## 4. Fixtures synthétiques

Créer de petites séries artificielles pour :

- cross exact ;
- pas de cross ;
- égalité ;
- gaps ;
- triangle clair ;
- double top tolérance limite ;
- invalidation ;
- first-hit simple ;
- double first-hit même candle ambigu.

## 5. Tests d'intégrité data

- unicité ;
- chronologie ;
- OHLC cohérent ;
- gaps ;
- idempotence de sync ;
- dernière candle close correctement identifiée.

## 6. Golden/reference tests

Pour les indicateurs, conserver de petites séries et sorties attendues versionnées. Si une dépendance externe change un calcul, la différence doit être examinée et documentée.

## 7. Tests d'API

- validation des timestamps/timeframes ;
- bornes de pagination ;
- erreurs structurées ;
- ordre stable ;
- sérialisation numérique ;
- context JSON invalides rejetés proprement.

## 8. Performance

Pas de micro-optimisation sans mesure.

Tests ciblés à P10 :

- lecture chart sur période usuelle ;
- résolution d'un contexte simple sur historique complet ;
- analyse forward de milliers d'anchors ;
- taille des payloads.

## 9. Definition of Done d'une feature

- contrat documenté ;
- tests unitaires ;
- cas limites ;
- causalité vérifiée si applicable ;
- migration si nécessaire ;
- API documentée si exposée ;
- UI testée si visible ;
- `CURRENT_STATE.md` actualisé.

## 10. Couverture P2 réellement présente

Le lot P2 ajoute des tests exécutables pour :

- parsing d'une kline Binance sans passage par `float` ;
- retry après `429` ;
- validation des timeframes et du calendrier mensuel ;
- détection et comptage des gaps ;
- idempotence d'upsert ;
- mise à jour d'une bougie existante ;
- backfill puis replay idempotent sur une base SQLite de test ;
- health/configuration existantes.

La validation finale doit également inclure localement PostgreSQL réel, migration Alembic et un backfill Binance `1d` avant de lancer les timeframes plus volumineux.


## P4

Les tests couvrent : warm-up et valeurs de référence simples, propagation de provenance, crosses/seuils/breakouts, rebuild remplaçable, persistance events/snapshots et contrats API. La validation locale requiert `ruff`, `mypy`, `pytest`, `eslint`, `tsc` et `next build`.

## P6A — tests Forward Analysis

Les tests P6A couvrent notamment :

- contexte `event + indicator + pattern transition récente` ;
- séquence ordonnée avec fenêtre maximale ;
- condition finale sur le dernier anchor ;
- rendement / max upside / max downside ;
- temps vers les extrêmes ;
- first-hit simple ;
- `ambiguous_same_candle` ;
- censure de fin de série ;
- exclusion des occurrences incomplètes des agrégations ;
- persistance d'un `analysis_run` ;
- contrats HTTP `/analysis/resolve` et `/analysis/forward`.

Avant analyse massive en `1m`, benchmarker le temps d'exécution et le nombre d'anchors. Ne pas optimiser avant mesure.

## P7A — tests spécifiques

Le lot ajoute des tests pour :

- création d'une définition et révision 1 ;
- création d'une nouvelle révision ;
- détection d'un conflit `expected_revision` ;
- duplication depuis une révision historique et filiation ;
- archivage et interdiction de réviser une définition archivée ;
- filtre `native_only` appliqué aux anchors avant forward ;
- persistance du filtre de provenance dans `analysis_runs` ;
- exécution API d'une révision sauvegardée et liaison run ↔ définition ;
- listing des runs ;
- comparaison sur intersection d'horizons et warnings de compatibilité ;
- cycle migration `0008 → 0007 → 0008`.

Baseline reconstruite P7A : 45 tests pytest PASS.


## P8A — tests de calibration des patterns

Les tests couvrent :

- application des mêmes règles P5.v2 aux pivots P5 et ZigZag ;
- candidat double top accepté sur P5 et rejeté sur ZigZag avec raison explicite ;
- `detected_at` égal à la dernière confirmation de pivot ;
- rebuild et persistance du snapshot P8A ;
- registry/status/candidates/summary API ;
- cycle migration `0010 → 0009 → 0010`.

P8A ne modifie aucun test golden de production P5 : toute variation des patterns P5 existants serait une régression.


## P8B — validation frontend calibration

Validation automatisée locale :

```text
make frontend-check
  -> pnpm lint
  -> pnpm typecheck
  -> pnpm build
```

Smoke tests minimum sur `BTCUSDC 1d` après `patterns-calibrate` :

1. l'onglet Calibration affiche les mêmes compteurs que `/pattern-calibration/status` ;
2. le tableau P5/ZigZag correspond à `/summary` ;
3. les filtres source / accepté-rejeté / famille / type modifient correctement la liste ;
4. sélectionner un candidat rejeté affiche `primary_rejection_reason`, toutes les raisons, métriques et points ;
5. sélectionner un candidat accepté P5 affiche l'état de déduplication lorsque disponible ;
6. le chart recharge la période historique du candidat et le centre ;
7. les points sont dessinés à `time` et l'inspecteur conserve `confirmed_at` / `detected_at` ;
8. quitter l'inspection retire l'overlay diagnostic ;
9. les overlays P5, ZigZag, indicators et events existants restent fonctionnels ;
10. navigation occurrence P7B et focus pattern P5 continuent de fonctionner sans overlay de calibration résiduel.

Quand des snapshots P8A existent pour `4h` et `1h`, répéter l'inspection visuelle sur ces timeframes conformément au contrat méthodologique P5.
