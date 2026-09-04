# P2 lint/type-check fix

Apply the contents of this patch at the repository root, preserving paths and replacing existing files.

Then run:

```powershell
make backend-test
make backend-check
```

Expected result:
- pytest: 12 tests pass
- Ruff: no B008 / UP043 / I001 errors from the files patched here
- mypy runs after Ruff succeeds

The patch also keeps `pythonpath = ["."]` in pytest configuration so `app` imports work on Windows.
