from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTIVE_DOCS = [
    *ROOT.glob("*.md"),
    *[p for p in (ROOT / "docs").rglob("*.md") if "legacy" not in p.parts],
]

errors: list[str] = []
for path in ACTIVE_DOCS:
    text = path.read_text(encoding="utf-8")
    if "BTCUSDT" in text:
        errors.append(f"stale symbol BTCUSDT in {path.relative_to(ROOT)}")

if errors:
    raise SystemExit("\n".join(errors))

print(f"scope check OK: {len(ACTIVE_DOCS)} active Markdown files use BTCUSDC consistently")
