# Context Explorer — P7A

## But

P7A transforme les requêtes P6 en objets réutilisables sans introduire de stratégie, de backtest ou de décision de trading.

Le modèle distingue deux objets :

```text
Saved Analysis Definition
  ├─ clé stable
  ├─ révision 1..N immuable
  ├─ contexte OU séquence
  ├─ horizons / first-hit
  └─ filtre de provenance d'anchor
          ↓ exécution
Analysis Run
  ├─ run_key immuable
  ├─ versions moteur/registries
  ├─ résumé statistique
  └─ lien optionnel définition + révision
```

## Définitions versionnées

Une définition sauvegardée contient :

- nom et description ;
- timeframe ;
- `context` ou `sequence`, exactement un des deux ;
- horizons forward ;
- seuils first-hit ;
- filtre de provenance d'anchor ;
- versions des registries P4/P5 au moment de la révision.

Toute modification analytique crée une **nouvelle révision**. L'API utilise `expected_revision` pour éviter qu'un client écrase silencieusement une révision créée entre-temps. Un conflit retourne HTTP 409.

Les révisions précédentes restent lisibles et exécutables. Il n'existe pas de suppression destructive en P7A.

## Duplication et filiation

Une définition peut être dupliquée depuis sa révision courante ou une révision historique. La copie reçoit :

- une nouvelle `definition_key` ;
- `revision = 1` ;
- `parent_definition_key` ;
- `parent_revision`.

Cela permet à P7B de montrer qu'une variante vient d'un contexte de référence sans confondre les historiques.

## Archivage

L'archivage masque la définition des listes actives par défaut mais ne supprime ni la définition, ni ses révisions, ni ses runs. Une définition archivée ne peut pas être révisée tant qu'elle n'est pas réactivée.

## Provenance

P7A v1 filtre uniquement la **provenance de l'anchor** :

- `all` ;
- `native_only` ;
- `synthetic_only`.

Le filtre est appliqué après résolution causale des anchors et avant lecture des outcomes futurs.

`future_contains_synthetic` reste une mesure de l'outcome P6. P7A ne transforme pas un horizon synthétique en faux `data_gap` ou en fausse censure. P7B pourra segmenter ces outcomes explicitement.

## Exécution d'une définition

`POST /api/v1/analysis/definitions/{definition_key}/run` recharge une révision précise, reconstruit une requête P6 canonique et appelle le même `ForwardAnalysisService` que `/analysis/forward`.

Si `persist_run=true`, le run stocke aussi :

- `saved_definition_key` ;
- `saved_definition_revision` ;
- `anchor_provenance_filter`.

Ainsi un run reste traçable jusqu'au contrat analytique exact qui l'a produit.

## Comparaison de runs

`POST /api/v1/analysis/compare-runs` accepte 2 à 8 `run_key`.

La comparaison :

- calcule l'intersection des horizons disponibles ;
- aligne moyenne, médiane, P25/P75, excursions et first-hit ;
- conserve les nombres complets/incomplets ;
- n'élit jamais un « meilleur » contexte ;
- émet des avertissements si timeframe, type de requête, versions moteur/registries ou filtre de provenance diffèrent.

Une comparaison est descriptive. Elle n'est ni un classement de stratégies ni un test de performance de trading.

## Routes P7A

```text
POST /api/v1/analysis/definitions
GET  /api/v1/analysis/definitions
GET  /api/v1/analysis/definitions/{definition_key}
PUT  /api/v1/analysis/definitions/{definition_key}
GET  /api/v1/analysis/definitions/{definition_key}/revisions
POST /api/v1/analysis/definitions/{definition_key}/duplicate
POST /api/v1/analysis/definitions/{definition_key}/archive
POST /api/v1/analysis/definitions/{definition_key}/run

GET  /api/v1/analysis/runs
POST /api/v1/analysis/compare-runs
```

La route P6 existante `GET /api/v1/analysis/runs/{run_key}` reste disponible et expose désormais les métadonnées P7A additionnelles.

## Frontend P7B

Le frontend utilise les `analysis_runs` persistés comme pont entre le builder libre P6B et les définitions versionnées P7A. Cela évite de reconstruire côté navigateur une définition différente de celle réellement exécutée.

Workflow recommandé :

```text
Builder P6B
  -> run persisté
  -> sauvegarder comme définition OU nouvelle révision
  -> révision immuable
  -> recharger dans le builder / rejouer
  -> comparer plusieurs runs
```

Une occurrence issue du replay d'une révision peut être ouverte sur le chart. Le workspace recharge environ 90 bougies avant et après l'anchor (dans les limites de la couverture), puis centre Lightweight Charts sur la date ciblée.

Limites volontaires P7B :

- les listes chargent jusqu'à 100 définitions/runs ; pagination complète reportée au hardening ;
- le panneau de replay affiche au maximum 30 occurrences, tandis que les statistiques restent calculées sur toutes les occurrences ;
- les runs `query_kind=anchors` restent comparables mais ne peuvent pas être convertis en définition P7A, qui accepte uniquement `context` et `sequence`.
