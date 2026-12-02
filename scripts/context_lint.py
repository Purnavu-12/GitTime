from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESIGN_DIR = ROOT / "design-notes"


def fail(message: str) -> None:
    print(f"context-lint: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    index = (DESIGN_DIR / "README.md").read_text()
    notes = sorted(DESIGN_DIR.glob("[0-9][0-9][0-9][0-9]-*.md"))
    indexed = set(re.findall(r"\]\((\d{4}-[^)]+\.md)\)", index))
    missing = [note.name for note in notes if note.name not in indexed]
    stale = sorted(indexed - {note.name for note in notes})
    if missing:
        fail(f"design notes missing from index: {', '.join(missing)}")
    if stale:
        fail(f"index points to missing notes: {', '.join(stale)}")

    required_headers = ("Status:", "Date:", "Revisit when:")
    for note in notes:
        text = note.read_text()
        absent = [header for header in required_headers if header not in text[:800]]
        if absent:
            fail(f"{note.relative_to(ROOT)} lacks {', '.join(absent)}")

    makefile = (ROOT / "Makefile").read_text()
    agent = (ROOT / "AGENT.md").read_text()
    promised = set(re.findall(r"^make ([a-z][a-z:-]+)", agent, flags=re.MULTILINE))
    targets = set(re.findall(r"^([a-z][a-z-]+):", makefile, flags=re.MULTILINE))
    absent_targets = sorted(promised - targets)
    if absent_targets:
        fail(f"AGENT.md promises missing Make targets: {', '.join(absent_targets)}")

    decisions = (ROOT / "memory" / "decisions-pending.md").read_text()
    if "## Open, undecided" not in decisions:
        fail("memory/decisions-pending.md lost its open-decisions section")

    print(
        f"context-lint: {len(notes)} design notes indexed; "
        f"{len(promised)} documented commands implemented"
    )


if __name__ == "__main__":
    main()
