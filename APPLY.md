# P4.4 — Frontend validation fix

Ce mini-patch corrige uniquement les erreurs ESLint remontées après P4.3.

## Fichiers remplacés

- `frontend/src/components/market/MarketWorkspace.tsx`
- `frontend/src/components/market/TradingViewChart.tsx`

## Correctifs

- échappe l'apostrophe JSX signalée par `react/no-unescaped-entities` ;
- supprime l'import `RAW_VOLUME_KEY` inutilisé ;
- déplace la mise à jour de `dataRef.current` hors du render vers un `useEffect`, conformément à React 19 ;
- conserve la réhydratation immédiate du chart et la restauration de la plage visible.

## Validation locale

Depuis la racine du dépôt :

```powershell
make frontend-check
```
