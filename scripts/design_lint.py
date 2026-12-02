from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps" / "web"
SOURCE_SUFFIXES = {".css", ".ts", ".tsx"}
HEX_COLOR = re.compile(r"(?<![A-Za-z0-9])#[0-9a-fA-F]{3,8}\b")
ARBITRARY_DURATION = re.compile(r"duration-\[[^\]]+\]")


def main() -> None:
    errors: list[str] = []
    for path in WEB.rglob("*"):
        if not path.is_file() or path.suffix not in SOURCE_SUFFIXES:
            continue
        if any(part in {"node_modules", ".next"} for part in path.parts):
            continue
        text = path.read_text()
        for line_number, line in enumerate(text.splitlines(), start=1):
            if HEX_COLOR.search(line):
                errors.append(f"{path.relative_to(ROOT)}:{line_number}: raw hex color")
            if ARBITRARY_DURATION.search(line):
                errors.append(f"{path.relative_to(ROOT)}:{line_number}: un-tokenized duration")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        raise SystemExit(1)
    print("design-lint: color and motion tokens are clean")


if __name__ == "__main__":
    main()
