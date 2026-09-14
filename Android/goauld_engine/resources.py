# -*- coding: utf-8 -*-
"""Auflösung von Asset-Pfaden für die Lexikon-Dateien (PC und Android gemeinsam).

``get_app_dir()`` liefert das Verzeichnis, in dem YAML-Lexikon, Sprachpakete
und Markdown-Wörterbücher gesucht werden. Reihenfolge:

1. ``GOAULD_ASSETS_DIR`` bzw. ``FLET_ASSETS_DIR`` (Flet/Android setzt letzteres)
2. PyInstaller (``sys.frozen``): ``<exe>/assets``, ``<exe>``, ``<_MEIPASS>/assets``, ``<_MEIPASS>``
3. Dev-Modus: ``<app-root>/assets`` neben dem ``goauld_engine``-Paket
4. Fallback: ``goauld_engine/`` bzw. der App-Root
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

# Markdown-Wörterbücher. Primär die ASCII-sicheren Namen aus shared/assets,
# zusätzlich die alten Android-Namen (Goa_uld-…), damit ältere Bundles laufen.
MD_CANDIDATES_EN = [
    "Goauld-Dictionary.md",
    "Goauld-Fictionary.md",
    "Goa_uld-Dictionary.md",
    "Goa_uld-Fictionary.md",
]
MD_CANDIDATES_DE = [
    "Goauld-Woerterbuch.md",
    "Goauld-Neologikum.md",
    "Goa_uld-Wörterbuch.md",
    "Goa_uld-Neologikum.md",
]
MD_CANDIDATES = MD_CANDIDATES_EN + MD_CANDIDATES_DE

# Dateien, deren Existenz ein Asset-Verzeichnis kennzeichnet.
_ASSET_MARKERS: tuple[str, ...] = (
    "goauld_lexicon.yaml",
    "goa_uld_lexicon.yaml",
    "goauld_overrides.yaml",
    "goauld_root_registry.yaml",
    "GOAULD_GRAMMAR.md",
    *MD_CANDIDATES,
)


def _has_assets(path: Path) -> bool:
    return path.is_dir() and any((path / name).exists() for name in _ASSET_MARKERS)


def get_app_dir() -> Path:
    """Liefert das Verzeichnis, in dem Asset-Dateien gesucht werden."""
    # ── Flet-Mobile / Android oder manueller Override ────────────────────────
    env_dir = os.environ.get("GOAULD_ASSETS_DIR") or os.environ.get("FLET_ASSETS_DIR")
    if env_dir:
        p = Path(env_dir)
        if p.is_dir():
            if _has_assets(p):
                log.debug("get_app_dir: ENV-Asset-Verzeichnis: %s", p)
                return p
            # Verzeichnis existiert, Assets liegen evtl. in einem Unterordner
            for root, _dirs, files in os.walk(str(p)):
                if any(name in files for name in _ASSET_MARKERS):
                    found = Path(root)
                    log.debug("get_app_dir: Assets im Unterordner gefunden: %s", found)
                    return found
            log.warning("get_app_dir: ENV gesetzt (%s), aber keine Asset-Dateien gefunden", p)
            return p
        log.warning("get_app_dir: ENV-Asset-Verzeichnis existiert nicht: %s", p)

    # ── PyInstaller (Windows-EXE) ────────────────────────────────────────────
    if getattr(sys, "frozen", False):
        exe_parent = Path(sys.executable).parent
        candidates = [exe_parent / "assets", exe_parent]
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates += [Path(meipass) / "assets", Path(meipass)]
        for cand in candidates:
            if _has_assets(cand):
                log.debug("get_app_dir: frozen, Assets in %s", cand)
                return cand
        log.warning("get_app_dir: frozen, aber kein Asset-Verzeichnis gefunden (%s)", exe_parent)
        return exe_parent

    # ── Dev-Modus: <app-root>/assets ─────────────────────────────────────────
    engine_dir = Path(__file__).resolve().parent
    app_root = engine_dir.parent
    assets = app_root / "assets"
    if _has_assets(assets):
        return assets
    if _has_assets(engine_dir):
        return engine_dir
    if _has_assets(app_root):
        return app_root

    log.warning("get_app_dir: Kein Asset-Verzeichnis gefunden! Fallback auf %s", app_root)
    return app_root


def _find_all(candidates: list[str], hint: Optional[str] = None) -> list[str]:
    """Sucht ALLE vorhandenen Dateien aus einer Kandidatenliste (ohne Duplikate)."""
    app_dir = get_app_dir()
    meipass = getattr(sys, "_MEIPASS", None)
    found: list[str] = []
    seen: set[str] = set()

    if hint and Path(hint).is_file():
        resolved = str(Path(hint).resolve())
        seen.add(resolved)
        found.append(str(hint))

    for name in candidates:
        search_paths = [
            app_dir / name,
            Path.cwd() / name,
            Path.cwd() / "assets" / name,
        ]
        if meipass:
            search_paths += [Path(meipass) / "assets" / name, Path(meipass) / name]
        for p in search_paths:
            if p.is_file():
                resolved = str(p.resolve())
                if resolved not in seen:
                    seen.add(resolved)
                    found.append(str(p))
                break  # nächster Kandidat

    return found


def find_md_files(hint_en: Optional[str] = None,
                  hint_de: Optional[str] = None) -> tuple[list[str], list[str]]:
    """Sucht alle EN- und DE-Wörterbuchdateien. Gibt ([en_paths], [de_paths]) zurück."""
    en = _find_all(MD_CANDIDATES_EN, hint_en)
    de = _find_all(MD_CANDIDATES_DE, hint_de)
    return en, de


def get_app_dir_public() -> Path:
    """Public alias für get_app_dir."""
    return get_app_dir()
