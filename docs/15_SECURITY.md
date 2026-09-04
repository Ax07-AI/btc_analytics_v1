# Sécurité — périmètre local V1

## 1. Hypothèse

La V1 est une application locale. Elle n'est pas conçue comme un service public Internet.

## 2. Secrets

- aucun secret dans Git ;
- variables d'environnement pour les secrets éventuels ;
- ne jamais exposer une clé fournisseur au frontend ;
- préférer les endpoints publics Binance pour les données publiques lorsque possible.

## 3. Validation API

Même localement :

- validation stricte des timeframes ;
- validation des timestamps ;
- limite de plage/payload raisonnable ;
- pas de SQL construit depuis une chaîne utilisateur brute ;
- DSL de contexte validée par schéma.

## 4. CORS

Limiter les origines au frontend local configuré en développement.

## 5. Exposition future

Si l'application devient accessible sur un réseau ou Internet, une revue dédiée sera nécessaire : authentification, reverse proxy, TLS, rate limiting, secrets et permissions DB.
