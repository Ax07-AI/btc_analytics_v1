# P4.3 — Indicator UI complète

Ce lot est un **overlay frontend + documentation** à appliquer sur l'état P4.2 validé.

Il ne contient :

- aucune migration ;
- aucune modification du backend ;
- aucun composant shadcn/ui remplacé ;
- aucun changement des calculs `p4.v1`.

## 1. Précondition

Le dépôt doit déjà contenir P4/P4.2 et les endpoints suivants doivent répondre :

```text
/api/v1/analysis/indicators/registry
/api/v1/analysis/events/registry
/api/v1/analysis/indicators
/api/v1/analysis/events
```

## 2. Application

Extraire le contenu du ZIP à la racine du dépôt :

```text
E:\Projet-dev\btc_analytics_bootstrap
```

Accepter le remplacement des fichiers présents dans l'overlay.

## 3. Validation technique

Aucune migration n'est nécessaire.

```powershell
make frontend-check
```

Le backend n'est pas modifié, mais un contrôle complet peut être relancé si souhaité :

```powershell
make backend-check
```

## 4. Validation visuelle

Lancer :

```powershell
make backend-dev
make frontend-dev
```

Puis ouvrir `http://localhost:3000`.

Vérifier au minimum :

1. EMA20/50/200 + volume sont actifs par défaut ;
2. chaque SMA/EMA peut être activée indépendamment ;
3. RSI, Stoch RSI, ROC, MACD, ATR, ADX/DMI, OBV, MFI et CMF créent leurs panes ;
4. VWAP, Bollinger, Donchian et rolling highs/lows apparaissent sur le prix ;
5. Volume SMA et Volume ratio sont activables ;
6. le chart reste visible après chaque toggle ;
7. le zoom/plage visible est conservé après un toggle ;
8. les markers disponibles changent selon les séries actives ;
9. ROC, ADX/DMI, volume et MFI proposent maintenant aussi leurs markers ;
10. `Tout masquer` laisse uniquement les chandeliers ;
11. `Vue par défaut` restaure EMA20/50/200 + volume.

## 5. Git

Ne créer le tag P4 final qu'après validation locale complète.

```powershell
git add .
git commit -m "feat: complete indicator chart controls"
```

Si `p4-indicators-events` n'a pas encore été créé, il peut ensuite pointer vers ce commit. S'il existe déjà localement, le déplacer uniquement si P4.3 doit faire partie du jalon P4 final.
