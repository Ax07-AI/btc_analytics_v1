# P7D.1 — React effect lint fix

Overlay frontend only.

## Fix

`MarketWorkspace.tsx` no longer calls layout `setState` synchronously inside the mount effect. Reading/restoring `localStorage` preferences is scheduled with `requestAnimationFrame`, with cancellation on unmount.

## Apply

Extract this ZIP at the repository root, then run:

```powershell
make frontend-check
```

If green and P7D is currently the untagged HEAD commit with the wrong ZigZag message, amend it:

```powershell
git add .
git commit --amend -m "feat: polish chart-first workbench UX"
git tag p7d-workbench-ux
```

Do not recreate or move `p7c-b-zigzag-frontend`; it already exists and should remain on the earlier ZigZag frontend commit.
