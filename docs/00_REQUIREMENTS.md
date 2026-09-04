# Exigences produit et techniques

Ce document transforme la vision en exigences vérifiables. Les identifiants doivent être conservés lors des évolutions afin de faciliter la traçabilité.

## Exigences fonctionnelles

### Market Data

- **FR-MD-001** — Le système doit récupérer les bougies historiques `BTCUSDC` depuis Binance Spot.
- **FR-MD-002** — Le système doit gérer plusieurs timeframes configurés.
- **FR-MD-003** — Chaque timeframe configuré doit être récupéré directement depuis la série correspondante du fournisseur en V1, sans reconstruction silencieuse depuis un autre timeframe.
- **FR-MD-004** — Le téléchargement historique doit être reprenable et idempotent.
- **FR-MD-005** — Le système doit détecter les gaps et doublons.
- **FR-MD-006** — Le système doit synchroniser les nouvelles bougies après le backfill initial.
- **FR-MD-007** — La couverture disponible doit être consultable.

### Indicateurs

- **FR-IND-001** — Le système doit calculer des indicateurs techniques versionnés.
- **FR-IND-002** — Une définition d'indicateur doit inclure ses paramètres et sa politique de warm-up.
- **FR-IND-003** — Les valeurs doivent être persistées ou reproductibles de manière canonique côté backend.
- **FR-IND-004** — Le frontend ne doit pas créer une seconde implémentation divergente des indicateurs.

### Events

- **FR-EVT-001** — Le système doit détecter des événements ponctuels à partir des candles/indicateurs.
- **FR-EVT-002** — Un événement doit être horodaté au moment où il devient connaissable.
- **FR-EVT-003** — Un événement doit conserver sa définition, sa version, ses paramètres et une evidence explicative.
- **FR-EVT-004** — La détection doit être idempotente.
- **FR-EVT-005** — Les événements persistés de V1 doivent reposer sur des bougies closes.

### Patterns

- **FR-PAT-001** — Le système doit détecter des figures chartistes avec des règles explicites.
- **FR-PAT-002** — Une figure doit pouvoir évoluer par transitions d'état horodatées.
- **FR-PAT-003** — Le système doit distinguer le temps géométrique d'un pivot et le temps auquel ce pivot devient connaissable lorsque nécessaire.
- **FR-PAT-004** — La géométrie utile au rendu doit être exposable au frontend.
- **FR-PAT-005** — Une confirmation historique ne doit jamais dépendre d'une bougie postérieure au timestamp de connaissance enregistré.

### Contextes & séquences

- **FR-CTX-001** — L'utilisateur doit pouvoir combiner un event anchor avec des conditions d'indicateurs.
- **FR-CTX-002** — L'utilisateur doit pouvoir ajouter des conditions liées aux patterns.
- **FR-CTX-003** — L'utilisateur doit pouvoir exprimer des fenêtres en nombre de bougies.
- **FR-SEQ-001** — L'utilisateur doit pouvoir définir plusieurs étapes ordonnées.
- **FR-SEQ-002** — Le timestamp anchor final d'une séquence doit être explicite.
- **FR-SEQ-003** — La résolution d'un contexte/séquence doit produire une liste reproductible d'occurrences historiques.

### Forward Analysis

- **FR-FWD-001** — Le moteur doit recevoir des anchors déterminés avant observation du futur.
- **FR-FWD-002** — Il doit calculer les rendements futurs à plusieurs horizons en bougies.
- **FR-FWD-003** — Il doit calculer l'excursion haussière et baissière maximale sur chaque horizon.
- **FR-FWD-004** — Il doit calculer le temps jusqu'aux extrêmes.
- **FR-FWD-005** — Il doit supporter une analyse first-hit de seuils paramétrés.
- **FR-FWD-006** — Un double franchissement intra-bougie dont l'ordre est inconnu doit être marqué ambigu.
- **FR-FWD-007** — Les occurrences sans assez de futur doivent être marquées incomplètes par horizon.
- **FR-FWD-008** — Le moteur doit fournir des statistiques descriptives et le nombre d'occurrences.

### Frontend

- **FR-UI-001** — Le système doit afficher les chandeliers BTCUSDC.
- **FR-UI-002** — L'utilisateur doit pouvoir sélectionner le timeframe.
- **FR-UI-003** — L'utilisateur doit pouvoir afficher/masquer des indicateurs.
- **FR-UI-004** — Les events doivent être affichables sous forme de markers.
- **FR-UI-005** — Les patterns doivent être affichables sous forme d'overlays/annotations.
- **FR-UI-006** — Une occurrence d'analyse doit permettre de revenir au chart centré sur son anchor.
- **FR-UI-007** — L'interface d'analyse doit afficher le sample size avec les statistiques.

## Exigences non fonctionnelles

- **NFR-001 Causalité** — Aucun calcul prétendument connu à T ne peut utiliser T+1 ou après.
- **NFR-002 Reproductibilité** — Données, paramètres et versions identiques doivent produire le même résultat.
- **NFR-003 Traçabilité** — Une donnée dérivée doit être reliée à sa définition/version.
- **NFR-004 UTC** — Les timestamps canoniques sont en UTC.
- **NFR-005 Idempotence** — Backfills et recalculs doivent pouvoir être rejoués sans duplication.
- **NFR-006 Intégrité** — Les gaps et incohérences de market data doivent être visibles.
- **NFR-007 Simplicité** — Une nouvelle infrastructure n'est ajoutée qu'après besoin mesuré.
- **NFR-008 Testabilité** — Les détecteurs doivent pouvoir être vérifiés sur des fixtures synthétiques.
- **NFR-009 Documentation** — Toute modification d'un contrat majeur doit mettre à jour la documentation associée.
- **NFR-010 Scope** — Aucun concept de stratégie, backtest, scanner, portefeuille ou ML n'est introduit dans le produit actuel.

## Critère global de conformité

Une fonctionnalité n'est pas terminée si elle satisfait visuellement l'UI mais viole la causalité, l'identité temporelle, la version de définition ou la reproductibilité.
