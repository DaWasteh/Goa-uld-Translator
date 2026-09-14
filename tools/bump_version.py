#!/usr/bin/env python3
"""Setzt die Version an allen Stellen des Monorepos gleichzeitig.

    python tools/bump_version.py 1.2.0
    python tools/sync_shared.py          # danach Engine-Kopien aktualisieren
    git commit -am "v1.2.0 ..." && git tag v1.2.0 && git push && git push origin v1.2.0
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EDITS = [
    (ROOT / "VERSION", re.compile(r"^\s*\S+\s*$"), "{v}\n"),
    (ROOT / "PC" / "goauld_translator.py",
     re.compile(r'^__version__\s*=\s*"[^"]+"', re.M), '__version__ = "{v}"'),
    (ROOT / "Android" / "pyproject.toml",
     re.compile(r'^version\s*=\s*"[^"]+"', re.M), 'version = "{v}"'),
    (ROOT / "shared" / "goauld_engine" / "__init__.py",
     re.compile(r'^ENGINE_VERSION\s*=\s*"[^"]+"', re.M), 'ENGINE_VERSION = "{v}"'),
]


def main() -> int:
    if len(sys.argv) != 2 or not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+.][0-9A-Za-z.-]+)?", sys.argv[1]):
        print("Aufruf: python tools/bump_version.py X.Y.Z", file=sys.stderr)
        return 2
    version = sys.argv[1]
    for path, rx, repl in EDITS:
        text = path.read_text(encoding="utf-8")
        new, n = rx.subn(repl.format(v=version), text, count=1)
        if n != 1:
            print(f"FEHLER: Versionsstelle in {path.relative_to(ROOT)} nicht gefunden", file=sys.stderr)
            return 1
        path.write_text(new, encoding="utf-8", newline="\n")
        print(f"  {path.relative_to(ROOT)} -> {version}")
    print("\nJetzt 'python tools/sync_shared.py' ausfuehren, damit die Engine-Kopien die neue Version tragen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
