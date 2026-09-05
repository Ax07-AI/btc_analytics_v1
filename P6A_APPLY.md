# Appliquer P6A — Forward Analysis Backend

## Précondition

Le dépôt local doit être sur l'état validé :

```text
tag: p5-chart-patterns
```

P6A est **backend + documentation uniquement**. Aucun fichier frontend n'est inclus.

## 1. Extraire l'overlay

Copier le contenu du ZIP à la racine de :

```text
E:\Projet-dev\btc_analytics_bootstrap
```

Accepter le remplacement des fichiers documentaires/backend présents.

## 2. Installer / migrer / vérifier

```powershell
make backend-install
make migrate
make backend-check
```

La migration attendue est :

```text
0006_chart_patterns -> 0007_forward_analysis
```

## 3. Démarrer FastAPI

```powershell
make backend-dev
```

Ouvrir :

```text
http://localhost:8000/docs
```

## 4. Smoke test contexte

Dans Swagger, `POST /api/v1/analysis/resolve` :

```json
{
  "timeframe": "1d",
  "anchor": {
    "kind": "event",
    "event_type": "ema_20_cross_50_up"
  },
  "conditions": [
    {
      "kind": "indicator",
      "indicator_key": "rsi_14",
      "op": "between",
      "min_value": 50,
      "max_value": 60
    }
  ],
  "max_occurrences": 100
}
```

Un résultat vide est possible selon les données ; l'important est un HTTP 200 et un contrat cohérent.

## 5. Smoke test forward

`POST /api/v1/analysis/forward` :

```json
{
  "timeframe": "1d",
  "context": {
    "timeframe": "1d",
    "anchor": {
      "kind": "event",
      "event_type": "ema_20_cross_50_up"
    }
  },
  "horizons": [1, 3, 5, 10, 20],
  "first_hit_up_pct": 2,
  "first_hit_down_pct": 2,
  "persist_run": true
}
```

Vérifier :

- `engine_version = p6.v1` ;
- `anchor_count >= 0` ;
- une ligne de statistiques par horizon ;
- `run_key` non nul si `persist_run=true` ;
- occurrences proches de fin de série éventuellement `complete=false`.

Puis :

```text
GET /api/v1/analysis/runs/{run_key}
```

## 6. Séquences

Tester ensuite `POST /api/v1/analysis/resolve-sequence` avec deux events connus.

## 7. Performance

Ne pas lancer immédiatement une requête massive sur tout l'historique `1m` avec des milliers d'anchors. Commencer par `1d`, puis `4h`, puis `1h`.

P6A.v1 privilégie la correction ; le mode batch SQL sera ajouté uniquement si les benchmarks le justifient.

## 8. Git

Ne taguer P6A qu'après validation locale :

```powershell
git add .
git commit -m "feat: add causal context sequence and forward analysis backend"
git tag p6a-forward-analysis-backend
```

P6B frontend sera un lot séparé.
