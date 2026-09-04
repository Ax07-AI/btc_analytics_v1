# Observabilité

## 1. Objectif

Pouvoir comprendre pourquoi une donnée manque ou pourquoi un calcul diffère sans debugger à l'aveugle.

## 2. Logs minimum

### Ingestion

- start/end ;
- source ;
- timeframe ;
- plage ;
- pages récupérées ;
- insertions/updates ;
- gaps ;
- erreurs fournisseur.

### Derived data

- definition key/version ;
- plage recalculée ;
- nombre de valeurs/events/pattern transitions produits ;
- anomalies.

### Analysis

- requête ou hash de requête ;
- nombre d'anchors ;
- horizons ;
- occurrences incomplètes ;
- durée.

## 3. Request correlation

Les requêtes API longues ou analytiques doivent pouvoir être corrélées à leurs logs via un identifiant de requête lorsque cela devient utile.

## 4. Metrics

Pas de stack de monitoring lourde en V1. Des compteurs/logs structurés suffisent au début.

Les métriques ne seront ajoutées que pour résoudre un besoin mesuré.
