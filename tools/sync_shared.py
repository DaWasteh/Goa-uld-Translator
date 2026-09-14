#!/usr/bin/env python3
"""Synchronisiert ``shared/`` (Single Source of Truth) nach ``PC/`` und ``Android/``.

    python tools/sync_shared.py          # Engine + Assets in beide Apps kopieren
    python tools/sync_shared.py --check  # nur prüfen (CI); Exit-Code 1 bei Abweichung

Verwaltet werden:
  shared/goauld_engine/**   -> PC/goauld_engine/, Android/goauld_engine/   (1:1-Spiegel)
  shared/assets/*           -> PC/assets/,        Android/assets/          (nur verwaltete Muster)

App-spezifische Dateien in den Ziel-Asset-Ordnern (z. B. Android/assets/android-licenses)
werden nicht angefasst.
"""

from __future__ import annotations

import argparse
import fnmatch
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED_ENGINE = ROOT / "shared" / "goauld_engine"
SHARED_ASSETS = ROOT / "shared" / "assets"
TARGETS = (ROOT / "PC", ROOT / "Android")

IGNORED_DIRS = {"__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache"}
MANAGED_ASSET_PATTERNS = (
    "goauld_*.yaml", "goauld_*.yml", "goa_uld_*.yaml",
    "Goauld-*.md", "Goa_uld-*.md", "GOAULD_GRAMMAR.md",
)


def _iter_files(base: Path):
    for p in sorted(base.rglob("*")):
        if p.is_dir():
            continue
        if any(part in IGNORED_DIRS for part in p.relative_to(base).parts):
            continue
        yield p.relative_to(base)


def _is_managed_asset(name: str) -> bool:
    return any(fnmatch.fnmatch(name, pat) for pat in MANAGED_ASSET_PATTERNS)


def _same(a: Path, b: Path) -> bool:
    return b.is_file() and a.read_bytes() == b.read_bytes()


def plan() -> list[tuple[str, Path, Path | None]]:
    """Liste von (Aktion, Ziel, Quelle). Aktion: 'copy' | 'delete'."""
    actions: list[tuple[str, Path, Path | None]] = []
    for target in TARGETS:
        # Engine: exakter Spiegel
        engine_dst = target / "goauld_engine"
        wanted = set(_iter_files(SHARED_ENGINE))
        for rel in sorted(wanted):
            src, dst = SHARED_ENGINE / rel, engine_dst / rel
            if not _same(src, dst):
                actions.append(("copy", dst, src))
        if engine_dst.is_dir():
            for rel in _iter_files(engine_dst):
                if rel not in wanted:
                    actions.append(("delete", engine_dst / rel, None))
        # Assets: nur verwaltete Muster
        assets_dst = target / "assets"
        wanted_assets = {p.name for p in SHARED_ASSETS.iterdir() if p.is_file()}
        for name in sorted(wanted_assets):
            src, dst = SHARED_ASSETS / name, assets_dst / name
            if not _same(src, dst):
                actions.append(("copy", dst, src))
        if assets_dst.is_dir():
            for p in sorted(assets_dst.iterdir()):
                if p.is_file() and _is_managed_asset(p.name) and p.name not in wanted_assets:
                    actions.append(("delete", p, None))
    return actions


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="nur prüfen, nichts schreiben")
    args = ap.parse_args()

    actions = plan()
    if not actions:
        print("shared/ ist mit PC/ und Android/ synchron.")
        return 0

    for action, dst, src in actions:
        rel = dst.relative_to(ROOT)
        if args.check:
            print(f"  [{action:6}] {rel}")
            continue
        if action == "copy":
            assert src is not None
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            print(f"  kopiert  {rel}")
        else:
            dst.unlink()
            print(f"  geloescht {rel}")

    if args.check:
        print(f"\n{len(actions)} Abweichung(en). Bitte in shared/ aendern und "
              "'python tools/sync_shared.py' ausfuehren.", file=sys.stderr)
        return 1
    print(f"\n{len(actions)} Datei(en) synchronisiert.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
