#!/usr/bin/env python3
"""Prüft, dass alle Versionsangaben im Monorepo übereinstimmen.

    python tools/check_version.py               # VERSION == PC == Android == Engine
    python tools/check_version.py --tag v1.1.0  # zusätzlich gegen Git-Tag prüfen
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SOURCES = {
    "VERSION": (ROOT / "VERSION", re.compile(r"^\s*(\d+\.\d+\.\d+\S*)\s*$")),
    "PC/goauld_translator.py": (ROOT / "PC" / "goauld_translator.py",
                                re.compile(r'^__version__\s*=\s*"([^"]+)"', re.M)),
    "Android/pyproject.toml": (ROOT / "Android" / "pyproject.toml",
                               re.compile(r'^version\s*=\s*"([^"]+)"', re.M)),
    "shared/goauld_engine/__init__.py": (ROOT / "shared" / "goauld_engine" / "__init__.py",
                                         re.compile(r'^ENGINE_VERSION\s*=\s*"([^"]+)"', re.M)),
}


def read_versions() -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for label, (path, rx) in SOURCES.items():
        m = rx.search(path.read_text(encoding="utf-8")) if path.is_file() else None
        out[label] = m.group(1) if m else None
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", help="Git-Tag, z. B. v1.1.0 (muss 'v' + VERSION sein)")
    args = ap.parse_args()

    versions = read_versions()
    width = max(len(k) for k in versions)
    for k, v in versions.items():
        print(f"  {k:<{width}}  {v or '- nicht gefunden -'}")

    distinct = set(versions.values())
    ok = len(distinct) == 1 and None not in distinct
    if not ok:
        print("\nFEHLER: Versionen weichen ab. Mit 'python tools/bump_version.py X.Y.Z' angleichen.",
              file=sys.stderr)
        return 1
    if args.tag and args.tag != f"v{versions['VERSION']}":
        print(f"\nFEHLER: Tag {args.tag!r} passt nicht zu VERSION {versions['VERSION']!r}.",
              file=sys.stderr)
        return 1
    print("\nVersionen konsistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
