#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║   STARGATE — GOA'ULD LINGUISTIC INTERFACE  ·  PC-Edition         ║
║   SGC Xenolinguistics Division  ·  Classification: LEVEL 28      ║
╚══════════════════════════════════════════════════════════════════╝

Bidirektionaler Übersetzer für die Goa'uld-Sprache aus der
Stargate-Franchise. Nutzt die gemeinsame Engine ``goauld_engine`` (identisch
mit der Android-App) und lädt das YAML-Lexikon samt Sprachpaketen aus
``assets/``; die vier Markdown-Wörterbücher dienen als Fallback.

Anforderungen:
    pip install customtkinter pyyaml

Verwendung:
    python goauld_translator.py
    python goauld_translator.py --md /pfad/zum/dictionary.md
    python goauld_translator.py --cli --dir goa2de --text "Jaffa kree"
"""

import argparse
import difflib
import logging
import re
import sys
from pathlib import Path
from typing import Optional

__version__ = "1.1.0"

# ── Gemeinsame Engine ─────────────────────────────────────────────────────────
# Quelle: shared/goauld_engine im Monorepo. Die Kopie in PC/goauld_engine wird
# mit `python tools/sync_shared.py` aktualisiert – hier nichts direkt ändern.
_APP_ROOT = Path(__file__).resolve().parent
if str(_APP_ROOT) not in sys.path:
    sys.path.insert(0, str(_APP_ROOT))

from goauld_engine import (  # noqa: E402
    ENGINE_VERSION,
    YAML_LOADER_AVAILABLE,
    SearchEngine,
    SentenceAnalyzer,
    load_full_lexicon,
    load_markdown_lexicon,
    normalize_lookup,
    parse_markdown_dictionary,
)
from goauld_engine import translator as _maps  # noqa: E402  (Laufzeit-Lookup-Maps)

# ── Logging Setup ─────────────────────────────────────────────────────────────
# Bei --noconsole (PyInstaller) gibt es kein stdout — Ausgabe in Logdatei.
def _setup_logging() -> logging.Logger:
    _frozen = getattr(sys, 'frozen', False)
    handlers: list[logging.Handler] = []
    if _frozen:
        # Logdatei neben der .exe ablegen
        _log_dir = Path(sys.executable).parent
        _log_file = _log_dir / "goauld_translator.log"
        try:
            handlers.append(logging.FileHandler(_log_file, encoding="utf-8"))
        except OSError:
            pass  # Wenn auch das nicht klappt, still ignorieren
    else:
        handlers.append(logging.StreamHandler(sys.stdout))

    logging.basicConfig(
        level=logging.INFO,
        format="[%(levelname)s] %(message)s",
        handlers=handlers,
    )
    return logging.getLogger(__name__)

log = _setup_logging()

if not YAML_LOADER_AVAILABLE:
    log.warning("PyYAML nicht verfügbar — falle auf den Markdown-Loader zurück (pip install pyyaml)")
if ENGINE_VERSION != __version__:
    log.warning("Engine-Version %s passt nicht zur App-Version %s — bitte tools/sync_shared.py ausführen",
                ENGINE_VERSION, __version__)


# ── Dependency Check ──────────────────────────────────────────────────────────

try:
    import customtkinter as ctk
    CTK_AVAILABLE = True
except ImportError:
    CTK_AVAILABLE = False
    # Auto-install NUR im Entwicklungskontext — NIEMALS in einer gepackten .exe.
    # sys.frozen wird von PyInstaller auf True gesetzt; ohne diesen Guard würde
    # subprocess.run(sys.executable) die .exe rekursiv in einer Endlosschleife
    # neu starten (~1000x/min → PC-Absturz).
    if not getattr(sys, 'frozen', False):
        try:
            import subprocess
            log.info("CustomTkinter nicht gefunden — versuche automatische Installation…")
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", "customtkinter", "--quiet"],
                capture_output=True, text=True, timeout=60,
            )
            if result.returncode == 0:
                import customtkinter as ctk  # type: ignore[import-untyped]  # noqa: I001
                CTK_AVAILABLE = True
                log.info("CustomTkinter erfolgreich installiert!")
            else:
                log.warning("CustomTkinter konnte nicht automatisch installiert werden.")
                log.warning("Manuelle Installation: python -m pip install customtkinter")
                log.warning("Falls pip defekt ist: python -m ensurepip --upgrade")
        except Exception as _install_err:
            log.warning("Auto-Install fehlgeschlagen: %s", _install_err)
            log.warning("Manuelle Installation: python -m pip install customtkinter")
    else:
        log.warning("CustomTkinter nicht im Bundle — GUI fällt auf Standard-Tkinter zurück.")

try:
    import tkinter as tk
    import tkinter.filedialog as filedialog
    import tkinter.messagebox as messagebox
    import tkinter.ttk as ttk
    TK_AVAILABLE = True
except ImportError:
    TK_AVAILABLE = False

# Tkinter availability is checked at GUI launch time, not here —
# CLI mode works without Tkinter.


# ─────────────────────────────────────────────────────────────────────────────
# DESIGN-KONSTANTEN  (SGC-Terminal  ·  Dark / Gold / Orange)
# ─────────────────────────────────────────────────────────────────────────────

C = {
    # Backgrounds
    "bg_root":      "#07090C",
    "bg_panel":     "#0B0F18",
    "bg_card":      "#101820",
    "bg_input":     "#0D1420",
    "bg_hover":     "#162030",
    "bg_select":    "#1A2D48",
    "bg_sentence":  "#0A1828",
    "bg_alt":       "#0E1822",
    # Gold palette
    "gold":         "#C8A040",
    "gold_dim":     "#604E1E",
    "gold_bright":  "#F0C050",
    "gold_text":    "#DEB850",
    # Orange / chevron-lit
    "orange":       "#C87020",
    "orange_bright":"#E89040",
    "orange_dim":   "#7A4010",
    "chevron":      "#D06820",
    # Blue / event horizon
    "blue_dim":     "#0A1828",
    "blue_mid":     "#133058",
    "blue_gate":    "#1A5898",
    "blue_bright":  "#2A80D8",
    # Gate-locked / found
    "locked":       "#226840",
    "locked_bright":"#38B060",
    "locked_dim":   "#143820",
    # Text
    "text_hi":      "#EAE0C8",
    "text_mid":     "#9A9080",
    "text_lo":      "#484030",
    "text_gold":    "#C8A040",
    "text_blue":    "#6898C8",
    "text_locked":  "#38B060",
    "text_kek":     "#904030",
    # Borders / separators
    "border":       "#1A1A10",
    "border_gold":  "#302818",
    "border_blue":  "#1A2840",
    "sep":          "#221E12",
    # Status colors
    "found":        "#40A060",
    "warn":         "#C87020",
    "error":        "#A03020",

    # NEU: SGC-Terminal Screen-Effekte
    "scanline":     "#00000010",    # Scanline-Overlay (transparent)
    "glow_gold":    "#F0C05030",    # Gold-Glow (transparent)
    "glow_blue":    "#2A80D820",    # Blau-Glow (transparent)
    "screen_tint":  "#0A182810",    # Gesamter Screen-Tint

    # NEU: SGC-spezifisch
    "sgc_green":    "#30A030",      # SGC Terminal-Grün (für Status)
    "sgc_green_dim":"#1A4020",      # Gedämpftes Grün
    "warning_red":  "#C03020",      # Warnung/Rot
    "warning_red_dim":"#401810",    # Gedämpftes Rot
    "card_border":  "#1A2840",      # Karten-Rand (blau)
    "card_border_g":"#302818",      # Karten-Rand (gold)

    # NEU v0.2.5: Classification Bar (TOP SECRET)
    "class_bg":     "#3A0A0A",      # Dunkles Rot — Background
    "class_border": "#601818",      # Rand der Classification-Bar
    "class_text":   "#F0A0A0",      # Heller roter Text
    "class_block":  "#904030",      # Block-Quadrate ■ ■ ■
    # NEU v0.2.5: Militär-Akzente
    "mil_amber":    "#D89020",      # Signal-Amber für Operator-ID
    "mil_text_dim": "#888070",      # Gedämpfter Military-Grau
    "phosphor_grn": "#40B060",      # Phosphor-Grün für LEDs
}

# Font helpers (tuples for Tkinter)
def F(size: int, weight: str = "normal", family: str = "Courier") -> tuple:
    return (family, size, weight)

FONT = {
    "display":  F(20, "bold"),
    "subtitle": F(10),
    "section":  F(11, "bold"),
    "label":    F(10),
    "body":     F(11),
    "body_bold":F(11, "bold"),
    "small":    F(9),
    "mono":     F(11),
    "entry":    F(13),
    "result":   F(12),
    "detail":   F(11),
    "tag":      F(9),
}

# Glyph decorations
GLYPH_SECTION  = "◈"
GLYPH_ARROW    = "→"
GLYPH_BULLET   = "▸"
GLYPH_SEP      = "─"
GLYPH_STAR     = "✦"
GLYPH_RING     = "◎"
GLYPH_GATE     = "⊕"
GLYPH_CHEVRON  = "▽"
GLYPH_LOCKED   = "◆"
GLYPH_FOUND    = "◉"
GLYPH_KEK      = "☓"

# Tab-Namen der rechten Detailansicht (add() und set() müssen exakt übereinstimmen)
TAB_BRIEFING = "  ◈ BRIEFING  "
TAB_DEBRIEF  = "  ⊕ DEBRIEF  "


# ─────────────────────────────────────────────────────────────────────────────
# ENGINE-ANBINDUNG  (Lexikon-Loader-Wrapper für GUI, CLI und Tests)
# ─────────────────────────────────────────────────────────────────────────────

def _load_lexicon() -> tuple[list[dict], list[str], dict, dict, dict, dict]:
    """
    Bevorzugter Loader: goauld_lexicon.yaml + goauld_overrides.yaml + alle
    Sprachpakete goauld_expansion_v*.yaml; fällt bei fehlendem YAML auf die
    vier Markdown-Wörterbücher zurück. Rückgabe:
        (entries, found_paths, de_map, en_map, secondary_de, secondary_en)
    """
    result = load_full_lexicon()
    log.info("Lexikon geladen (%s): %d Einträge · %s",
             result.source, len(result.entries),
             ", ".join(Path(p).name for p in result.found_paths) or "keine Datei")
    return (result.entries, result.found_paths, result.de_map, result.en_map,
            result.secondary_de, result.secondary_en)


def _load_mds(hint_en: Optional[str] = None,
              hint_de: Optional[str] = None) -> tuple[list[dict], list[str]]:
    """Reiner Markdown-Loader (``--md``). Rückgabe: (entries, found_paths)."""
    return load_markdown_lexicon(hint_en, hint_de)


# ─────────────────────────────────────────────────────────────────────────────
# GUI  — CustomTkinter / Tkinter
# ─────────────────────────────────────────────────────────────────────────────

class GoauldApp:
    """
    Haupt-GUI-Anwendung.  Läuft mit CustomTkinter (bevorzugt) oder
    Standard-Tkinter als Fallback.
    """

    # ─── Initialisierung ─────────────────────────────────────────────────────

    def __init__(self, md_path: Optional[str] = None) -> None:
        self._all_entries: list[dict] = []
        self._md_paths: list[str] = []
        # Secondary-Maps für "auch:"-UI — werden von _load_mds_app befüllt,
        # hier vorinitialisiert, damit die UI-Routinen (_run_live_translation,
        # _show_sentence_detail) sie sicher ansprechen können.
        self._secondary_de: dict[str, list[str]] = {}
        self._secondary_en: dict[str, list[str]] = {}
        self._load_mds_app(md_path)
        self._engine = SearchEngine(self._all_entries)
        self._analyzer = SentenceAnalyzer(self._engine)
        self._direction = "goa2de"
        self._lang_pref: str = "de"          # DE = Deutsch bevorzugt
        self._translation_mode: str = "extended"
        self._search_after_id: Optional[str] = None
        self._selected_entry: Optional[dict] = None
        self._sentence_mode: bool = False
        self._build_gui()

    # ─── Datenladen ──────────────────────────────────────────────────────────

    def _load_mds_app(self, hint: Optional[str] = None) -> None:
        """Lädt Lexikon. Mit explizitem `hint` → MD-Modus (User zeigt auf
        eine bestimmte Datei). Ohne hint → YAML bevorzugt, MD als Fallback.
        Füllt _all_entries, _md_paths sowie die Secondary-Maps für die UI."""
        if hint:
            # Expliziter MD-Pfad → klassischer MD-Loader (kein YAML-Lookup)
            entries, paths = _load_mds(hint_en=hint)
            secondary_de: dict[str, list[str]] = {}
            secondary_en: dict[str, list[str]] = {}
        else:
            entries, paths, _de_map, _en_map, secondary_de, secondary_en = _load_lexicon()
        self._all_entries  = entries
        self._md_paths     = paths
        self._secondary_de = secondary_de
        self._secondary_en = secondary_en

    def _get_secondary_alts(self, token: str, primary_goauld: str = "") -> list[str]:
        """Alternative Goa'uld-Übersetzungen für einen Quell-Token (nur bei
        DE/EN → Goa'uld sinnvoll).

        Respektiert `lang_pref`: EN-Nutzer bekommen zuerst die EN-Secondary-
        Map, DE-Nutzer die DE-Map; die jeweils andere dient als Fallback
        (z. B. englische Lehnwörter in deutschen Sätzen oder umgekehrt).

        Der Primärtreffer wird — falls übergeben — aus der Liste entfernt,
        damit die UI ihn nicht redundant als „auch:"-Alternative zeigt.
        """
        key = token.lower().strip()
        if self._lang_pref == "en":
            alts = self._secondary_en.get(key) or self._secondary_de.get(key, [])
        else:
            alts = self._secondary_de.get(key) or self._secondary_en.get(key, [])
        if primary_goauld:
            pg = primary_goauld.lower().strip()
            alts = [a for a in alts if a.lower() != pg]
        return alts

    # Legacy-Alias für den Datei-Browser (wird weiter unten aufgerufen)
    @property
    def _md_path(self) -> Optional[str]:
        """Erster gefundener Pfad – für Statusanzeige."""
        return self._md_paths[0] if self._md_paths else None

    # ─── GUI-Aufbau ──────────────────────────────────────────────────────────

    def _build_gui(self) -> None:
        if CTK_AVAILABLE:
            self._build_ctk()
        else:
            self._build_tk()

    # ── CustomTkinter variant ─────────────────────────────────────────────────

    def _build_ctk(self) -> None:
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.root = ctk.CTk()
        self.root.title("GOA'ULD LINGUISTIC INTERFACE — SGC")
        self.root.geometry("1100x760")
        self.root.minsize(900, 600)
        self.root.configure(fg_color=C["bg_root"])

        self._build_classification_bar_ctk()
        self._build_header_ctk()
        self._build_controls_ctk()
        self._build_main_ctk()
        self._build_statusbar_ctk()
        self._update_status()

    def _build_classification_bar_ctk(self) -> None:
        """TOP SECRET // SCI Klassifizierungsleiste — dauerhaft rot (SGC-Konvention)."""
        bar = ctk.CTkFrame(self.root, fg_color=C["class_bg"],
                           corner_radius=0, height=20,
                           border_width=0)
        bar.pack(fill="x", padx=0, pady=0)
        bar.pack_propagate(False)

        # Untere Trennlinie
        ctk.CTkFrame(self.root, fg_color=C["class_border"],
                     corner_radius=0, height=1).pack(fill="x", padx=0, pady=0)

        # Links: Blocks + Text
        left = ctk.CTkFrame(bar, fg_color="transparent")
        left.pack(side="left", padx=10)
        ctk.CTkLabel(
            left,
            text="■ ■ ■   TOP SECRET // SCI // STARGATE COMMAND   ■ ■ ■",
            font=("Courier", 10, "bold"),
            text_color=C["class_text"],
        ).pack(side="left")

        # Rechts: Clearance
        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.pack(side="right", padx=10)
        ctk.CTkLabel(
            right,
            text="CLEARANCE LEVEL 28 REQUIRED",
            font=("Courier", 10, "bold"),
            text_color=C["class_text"],
        ).pack(side="right")

    def _build_header_ctk(self) -> None:
        """SGC-Kommandoterminal Header mit animierten Chevron, Event-Horizon und Status-Badges."""
        hdr = ctk.CTkFrame(self.root, fg_color=C["bg_panel"],
                           corner_radius=0, height=110)
        hdr.pack(fill="x", padx=0, pady=0)
        hdr.pack_propagate(False)

        # ── Linke Chevron-Spalte (animiert) ──────────────────────────────
        self._chev_buttons = []
        chev_frame = ctk.CTkFrame(hdr, fg_color="transparent", width=50)
        chev_frame.pack(side="left", padx=(10, 0))
        chev_frame.pack_propagate(False)
        for i in range(7):
            btn = ctk.CTkButton(
                chev_frame, text="◆", font=("Courier", 8),
                fg_color="transparent", text_color=C["chevron"],
                hover_color=C["bg_panel"], width=16, height=10,
                corner_radius=0, border_width=0
            )
            btn.pack(pady=1)
            self._chev_buttons.append(btn)

        # ── Zentrale Titel-Sektion mit Event-Horizon ─────────────────────
        title_frame = ctk.CTkFrame(hdr, fg_color="transparent")
        title_frame.pack(side="left", padx=(10, 0), expand=True)

        # Pulsierender Event-Horizon-Glow (simuliert)
        self._eh_glow = ctk.CTkLabel(
            title_frame, text="⊕", font=("Courier", 28, "bold"),
            text_color=C["blue_gate"]
        )
        self._eh_glow.pack(anchor="n", pady=(6, 0))
        self._eh_phase = 0

        ctk.CTkLabel(
            title_frame,
            text="GOA'ULD LINGUISTIC INTERFACE",
            font=("Courier", 18, "bold"),
            text_color=C["gold_bright"],
        ).pack(anchor="w", pady=(2, 0))

        ctk.CTkLabel(
            title_frame,
            text="SGC XENOLINGUISTICS DIV  ·  SG-1 OPS  ·  FACILITY: CHEYENNE MOUNTAIN",
            font=("Courier", 9),
            text_color=C["text_blue"],
        ).pack(anchor="w")

        # ── Rechte Status-Sektion ────────────────────────────────────────
        status_frame = ctk.CTkFrame(hdr, fg_color="transparent")
        status_frame.pack(side="right", padx=(10, 10))

        # Wormhole Status Badge — top
        self._wormhole_var = ctk.StringVar(value="◎  WORMHOLE ESTABLISHED")
        self._wormhole_lbl = ctk.CTkLabel(
            status_frame,
            textvariable=self._wormhole_var,
            font=("Courier", 10, "bold"),
            text_color=C["phosphor_grn"],
        )
        self._wormhole_lbl.pack(anchor="e")

        # Operator-ID
        self._operator_var = ctk.StringVar(value="◈ OPERATOR: CIV-01 / JACKSON-D")
        ctk.CTkLabel(
            status_frame,
            textvariable=self._operator_var,
            font=("Courier", 9),
            text_color=C["mil_amber"],
        ).pack(anchor="e")

        # Stardate / Zulu-Zeit (einmal beim Start gesetzt — keine Animation)
        from datetime import datetime, timezone
        _now = datetime.now(timezone.utc)
        _doy = _now.timetuple().tm_yday
        _stardate = f"⧗ STARDATE {_now.year}.{_doy:03d}  ·  {_now.strftime('%H%M')} ZULU"
        ctk.CTkLabel(
            status_frame,
            text=_stardate,
            font=("Courier", 9),
            text_color=C["text_blue"],
        ).pack(anchor="e")

        # Lexikon-Counter  (wird per _entry_count_var aktualisiert)
        self._entry_count_var = ctk.StringVar(value="▸ LEXICON: — ENTRIES")
        ctk.CTkLabel(
            status_frame,
            textvariable=self._entry_count_var,
            font=("Courier", 9),
            text_color=C["mil_text_dim"],
        ).pack(anchor="e")

        # MD-Datei Badge
        src_text = ("◈ MD: " + Path(self._md_paths[0]).name[:28]
                    if self._md_paths else "◈ MD: KEIN WÖRTERBUCH")
        self._md_lbl = ctk.CTkLabel(
            status_frame,
            text=src_text,
            font=("Courier", 8),
            text_color=C["text_lo"],
        )
        self._md_lbl.pack(anchor="e")

        # Rechte Gate-Dekoration
        ctk.CTkLabel(hdr, text="⊕", font=("Courier", 34, "bold"),
                     text_color=C["blue_dim"]).pack(side="right", padx=(4, 6))

        # Animation starten
        self._animate_header_ctk()

    def _animate_header_ctk(self) -> None:
        """Pulsierender Event-Horizon und Chevron-Pulsation."""
        if not hasattr(self, '_chev_buttons'):
            return
        # Chevron pulsierend
        _base = C["chevron"]
        for i, btn in enumerate(self._chev_buttons):
            phase = (self._eh_phase + i) % 5
            if phase < 2:
                btn.configure(text_color=C["gold"])
            else:
                btn.configure(text_color=C["chevron"])
        # Event-Horizon Glow
        glow_color = C["blue_bright"] if self._eh_phase % 3 == 0 else C["blue_gate"]
        self._eh_glow.configure(text_color=glow_color)
        self._eh_phase = (self._eh_phase + 1) % 15
        self.root.after(500, self._animate_header_ctk)

    def _build_controls_ctk(self) -> None:
        """SGC-Eingabespalte mit EINGABE-Label und Direction-Toggle darunter."""
        # Haupt-Control-Leiste (höher für zwei Zeilen)
        ctrl = ctk.CTkFrame(self.root, fg_color=C["bg_panel"],
                            corner_radius=0, height=80)
        ctrl.pack(fill="x", padx=0, pady=(1, 0))
        ctrl.pack_propagate(False)

        # ── Zeile 1: EINGABE-Feld ────────────────────────────────────────
        inp_frame = ctk.CTkFrame(ctrl, fg_color="transparent")
        inp_frame.pack(fill="x", padx=14, pady=(8, 2))

        # "▸ INPUT" Label
        ctk.CTkLabel(
            inp_frame, text="▸ INPUT",
            font=("Courier", 10, "bold"),
            text_color=C["orange"]
        ).pack(side="left", padx=(0, 8))

        # Search icon
        ctk.CTkLabel(inp_frame, text="◎", text_color=C["orange"],
                     font=("Courier", 14)).pack(side="left", padx=(0, 4))

        # Search entry
        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", self._on_search_change)
        self._entry = ctk.CTkEntry(
            inp_frame,
            textvariable=self._search_var,
            placeholder_text="Jaffa, kree!  —  Deutsch, Englisch oder Goa'uld …",
            font=("Courier", 13),
            fg_color=C["bg_input"],
            border_color=C["gold_dim"],
            text_color=C["text_hi"],
            placeholder_text_color=C["text_lo"],
            border_width=1,
            corner_radius=2,
            height=30,
        )
        self._entry.pack(side="left", fill="x", expand=True, padx=(4, 4))
        self._entry.bind("<Escape>", lambda e: self._search_var.set(""))
        self._entry.bind("<Return>", lambda e: self._do_search())

        # Load MD Button (rechts)
        ctk.CTkButton(
            inp_frame,
            text="📂",
            width=36,
            height=30,
            fg_color=C["bg_card"],
            hover_color=C["bg_hover"],
            text_color=C["text_mid"],
            font=("Courier", 10),
            corner_radius=4,
            command=self._browse_md,
        ).pack(side="left", padx=(4, 0))

        # ── Zeile 2: Direction-Toggle + Language-Pref ────────────────────
        btn_frame = ctk.CTkFrame(ctrl, fg_color="transparent")
        btn_frame.pack(fill="x", padx=14, pady=(2, 6))

        # Direction toggle
        self._dir_var = ctk.StringVar(value="de2goa")
        seg = ctk.CTkSegmentedButton(
            btn_frame,
            values=["  DE/EN → Goa'uld  ",
                    "  Goa'uld → DE/EN  "],
            variable=self._dir_var,
            command=self._on_direction_change,
            fg_color=C["bg_card"],
            selected_color=C["gold_dim"],
            selected_hover_color=C["gold"],
            unselected_color=C["bg_card"],
            unselected_hover_color=C["bg_hover"],
            text_color=C["text_hi"],
            text_color_disabled=C["text_mid"],
            font=("Courier", 10, "bold"),
        )
        seg.pack(side="left", padx=(0, 8))
        seg.set("  DE/EN → Goa'uld  ")
        self._direction = "de2goa"

        # Language preference toggle (DE / EN)
        self._lang_btn_var = ctk.StringVar(value="🇩🇪 DE")
        self._lang_btn = ctk.CTkButton(
            btn_frame,
            textvariable=self._lang_btn_var,
            width=58,
            height=28,
            fg_color=C["locked_dim"],
            hover_color=C["locked"],
            text_color=C["locked_bright"],
            font=("Courier", 10, "bold"),
            corner_radius=4,
            command=self._toggle_lang_pref,
        )
        self._lang_btn.pack(side="left", padx=(0, 8))

        # Output mode selector (Canon / Extended / Literal / Goa'uld style)
        self._mode_label_to_value = {
            "Kanonisch": "canonical",
            "Erweitert": "extended",
            "Literal": "literal",
            "Goa'uld-Stil": "goauld_style",
        }
        self._mode_var = ctk.StringVar(value="Erweitert")
        self._mode_menu = ctk.CTkOptionMenu(
            btn_frame,
            values=list(self._mode_label_to_value.keys()),
            variable=self._mode_var,
            command=self._on_mode_change,
            width=122,
            height=28,
            fg_color=C["bg_card"],
            button_color=C["gold_dim"],
            button_hover_color=C["gold"],
            text_color=C["text_hi"],
            font=("Courier", 10, "bold"),
        )
        self._mode_menu.pack(side="left", padx=(0, 8))

        # Clear button
        ctk.CTkButton(
            btn_frame,
            text="✕",
            width=30,
            height=28,
            fg_color=C["bg_card"],
            hover_color=C["bg_hover"],
            text_color=C["gold_dim"],
            font=("Courier", 12),
            corner_radius=4,
            command=lambda: self._search_var.set(""),
        ).pack(side="left")

    def _build_main_ctk(self) -> None:
        """SGC-Hauptbereich: Links Ergebnisliste (450px), rechts Tabs + Live-Übersetzung."""
        # ── Resizable PanedWindow (horizontal sash) ───────────────────────
        self._paned = tk.PanedWindow(
            self.root,
            orient="horizontal",
            bg=C["blue_gate"],
            sashrelief="flat",
            sashwidth=6,
            sashpad=2,
            showhandle=False,
            bd=0,
        )
        self._paned.pack(fill="both", expand=True)

        # ── LEFT: Results panel (450px min, breiter) ──────────────────────
        left_outer = tk.Frame(self._paned, bg=C["bg_panel"])
        self._paned.add(left_outer, minsize=400, width=450, stretch="never")

        left = ctk.CTkFrame(left_outer, fg_color=C["bg_panel"], corner_radius=0)
        left.pack(fill="both", expand=True)
        left.rowconfigure(3, weight=1)
        left.columnconfigure(0, weight=1)

        ctk.CTkFrame(left, fg_color=C["blue_gate"],
                     corner_radius=0, height=2).grid(row=0, column=0, sticky="ew")

        # ── Left panel header (Intel Feed) ──────────────────────────────
        hdr_frame = ctk.CTkFrame(left, fg_color=C["bg_panel"], corner_radius=0)
        hdr_frame.grid(row=1, column=0, sticky="ew", padx=0, pady=0)
        hdr_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            hdr_frame,
            text=f"  {GLYPH_GATE}  INTERCEPT FEED",
            font=("Courier", 10, "bold"),
            text_color=C["blue_bright"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=8, pady=(4, 2))

        # Treffer-Counter rechts
        self._intel_count_var = ctk.StringVar(value="0 HITS")
        ctk.CTkLabel(
            hdr_frame,
            textvariable=self._intel_count_var,
            font=("Courier", 9, "bold"),
            text_color=C["mil_text_dim"],
            anchor="e",
        ).grid(row=0, column=1, sticky="e", padx=8, pady=(4, 2))

        # Blaue Trennlinie unter Intel-Feed-Header
        ctk.CTkFrame(left, fg_color=C["blue_gate"],
                     corner_radius=0, height=1).grid(row=2, column=0, sticky="ew")

        self._result_scroll = ctk.CTkScrollableFrame(
            left, fg_color=C["bg_panel"], corner_radius=0)
        self._result_scroll.grid(row=3, column=0, sticky="nsew")
        self._result_scroll.columnconfigure(0, weight=1)
        self._result_rows: list[ctk.CTkFrame | ctk.CTkLabel] = []

        # ── RIGHT: Tabs oben + Live-Übersetzung unten ─────────────────────
        right_outer = tk.Frame(self._paned, bg=C["bg_card"])
        self._paned.add(right_outer, minsize=400, stretch="always")

        right = ctk.CTkFrame(right_outer, fg_color=C["bg_card"], corner_radius=0)
        right.pack(fill="both", expand=True)
        right.rowconfigure(0, weight=0)   # Tabs
        right.rowconfigure(1, weight=1)   # Live-Übersetzung

        ctk.CTkFrame(right, fg_color=C["gold_dim"],
                     corner_radius=0, height=2).pack(fill="x")

        # Tabs (nur Detail + Satzanalyse, Übersetzer wird unten angezeigt)
        self._tabs = ctk.CTkTabview(
            right,
            fg_color=C["bg_card"],
            segmented_button_fg_color=C["bg_panel"],
            segmented_button_selected_color=C["gold_dim"],
            segmented_button_selected_hover_color=C["gold"],
            segmented_button_unselected_color=C["bg_panel"],
            segmented_button_unselected_hover_color=C["bg_hover"],
            text_color=C["text_hi"],
            text_color_disabled=C["text_mid"],
        )
        self._tabs.pack(fill="x", padx=6, pady=(4, 0))
        self._tabs.add(TAB_BRIEFING)
        self._tabs.add(TAB_DEBRIEF)

        # Tab-Separator
        ctk.CTkFrame(right, fg_color=C["gold_dim"],
                     corner_radius=0, height=1).pack(fill="x", padx=6, pady=(0, 0))

        # Detail tab
        detail_tab = self._tabs.tab("  ◈ BRIEFING  ")
        self._detail_text = ctk.CTkTextbox(
            detail_tab,
            fg_color=C["bg_card"],
            text_color=C["text_hi"],
            font=("Courier", 11),
            border_width=0, corner_radius=0,
            state="disabled", wrap="word",
        )
        self._detail_text.pack(fill="both", expand=True, padx=2, pady=2)

        # Satzanalyse tab
        sentence_tab = self._tabs.tab("  ⊕ DEBRIEF  ")
        self._sentence_text = ctk.CTkTextbox(
            sentence_tab,
            fg_color=C["bg_card"],
            text_color=C["text_hi"],
            font=("Courier", 11),
            border_width=0, corner_radius=0,
            state="disabled", wrap="word",
        )
        self._sentence_text.pack(fill="both", expand=True, padx=2, pady=2)

        # ── LIVE-ÜBERSETZUNG (immer sichtbar, unten) ──────────────────────
        live_frame = ctk.CTkFrame(right, fg_color=C["bg_card"], corner_radius=0)
        live_frame.pack(fill="both", expand=True, padx=6, pady=(4, 6))
        live_frame.rowconfigure(0, weight=0)
        live_frame.rowconfigure(1, weight=0)
        live_frame.rowconfigure(2, weight=1)
        live_frame.columnconfigure(0, weight=1)

        # Header: ⚡ LIVE-ÜBERSETZUNG + Status
        live_hdr = ctk.CTkFrame(live_frame, fg_color=C["blue_dim"], corner_radius=4)
        live_hdr.grid(row=0, column=0, sticky="ew", padx=0, pady=(0, 4))
        live_hdr.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            live_hdr,
            text="  ⚡ LIVE-TRANSMISSION  ·  OUTGOING",
            font=("Courier", 10, "bold"),
            text_color=C["gold_bright"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=8, pady=4)

        self._trans_status_lbl = ctk.CTkLabel(
            live_hdr, text="◉ SIGNAL LOCKED",
            font=("Courier", 9, "bold"),
            text_color=C["phosphor_grn"], anchor="e",
        )
        self._trans_status_lbl.grid(row=0, column=1, sticky="e", padx=8, pady=4)

        # Output-Bereich (groß, Gold-Highlight)
        self._trans_output = ctk.CTkTextbox(
            live_frame,
            fg_color=C["bg_input"],
            text_color=C["gold_bright"],
            font=("Courier", 14, "bold"),
            border_width=1,
            corner_radius=4,
            state="disabled",
            wrap="word",
        )
        self._trans_output.grid(row=1, column=0, sticky="ew", padx=0, pady=(0, 4))

        # Token-Breakdown (kleinere Schrift)
        self._trans_token_lbl = ctk.CTkLabel(
            live_frame,
            text="── ⊞ TOKEN BREAKDOWN ──",
            font=("Courier", 8, "bold"),
            text_color=C["gold_dim"],
        )
        self._trans_token_lbl.grid(row=2, column=0, sticky="ew", pady=(0, 2))

        self._trans_token_text = ctk.CTkTextbox(
            live_frame,
            fg_color=C["bg_card"],
            text_color=C["text_hi"],
            font=("Courier", 10),
            border_width=0,
            corner_radius=0,
            state="disabled",
            wrap="word",
        )
        self._trans_token_text.grid(row=3, column=0, sticky="nsew", pady=(0, 0))
        live_frame.rowconfigure(3, weight=1)

        self._trans_after_id: Optional[str] = None

        self._show_welcome_detail()

    def _build_statusbar_ctk(self) -> None:
        # Gold-Trennlinie ÜBER der Statusbar
        ctk.CTkFrame(self.root, fg_color=C["gold_dim"],
                     corner_radius=0, height=1).pack(fill="x", side="bottom")

        bar = ctk.CTkFrame(self.root, fg_color=C["bg_root"],
                           corner_radius=0, height=24)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        # DEFCON / Status-Prefix (links, fest)
        ctk.CTkLabel(
            bar,
            text="▽ DEFCON 3",
            font=("Courier", 9, "bold"),
            text_color=C["mil_amber"],
        ).pack(side="left", padx=(12, 14))

        # Haupt-Status (dynamisch)
        self._status_var = ctk.StringVar(value="")
        ctk.CTkLabel(
            bar,
            textvariable=self._status_var,
            font=("Courier", 9),
            text_color=C["text_mid"],
            anchor="w",
        ).pack(side="left", padx=0)

        # Rechts: Version
        ctk.CTkLabel(
            bar,
            text=f"▸ v{__version__}",
            font=("Courier", 9, "bold"),
            text_color=C["gold"],
        ).pack(side="right", padx=(6, 12))

        # MD-Datei
        md_name = (Path(self._md_paths[0]).name if self._md_paths else "NO LEXICON")
        ctk.CTkLabel(
            bar,
            text=f"◈ MD: {md_name}",
            font=("Courier", 9),
            text_color=C["text_lo"],
        ).pack(side="right", padx=6)

        # Scanline-Overlay (nur bei CustomTkinter)
        self._create_scanline_overlay()

    def _create_scanline_overlay(self) -> None:
        """Erzeugt ein Scanline-Overlay über die gesamte GUI (CRT-Monitor-Look)."""
        if not CTK_AVAILABLE:
            return

        # Canvas wird nach dem ersten Pack aktualisiert
        self.root.after(500, self._draw_scanlines)

    def _draw_scanlines(self) -> None:
        """Zeichnet horizontale Scanline-Linien über die gesamte GUI."""
        try:
            width = self.root.winfo_width()
            height = self.root.winfo_height()
        except Exception:
            width, height = 1100, 720

        self._scanline_canvas = tk.Canvas(
            self.root,
            width=max(width, 800),
            height=max(height, 550),
            bg=C["bg_root"],
            highlightthickness=0,
            bd=0,
        )
        self._scanline_canvas.place(x=0, y=0,
                                    width=max(width, 800),
                                    height=max(height, 550))
        # Der Canvas ist opak und wird als letztes platziert – er MUSS hinter alle
        # anderen Widgets gelegt werden, sonst verdeckt er die komplette GUI
        # (ab customtkinter 6.0 heben sich die Widgets nicht mehr selbst an).
        # Achtung: Canvas.lower() ist die Item-Methode (tag_lower) – für die
        # Widget-Stapelung muss tk.Misc.lower verwendet werden.
        tk.Misc.lower(self._scanline_canvas)

        # Zeichne horizontale Linien (alle 3px) — Tkinter-freundlich
        scanline_color = "#101820"  # Dunkles Panel-Farbe für subtile Scanlines
        for y in range(0, max(height, 550), 3):
            self._scanline_canvas.create_line(
                0, y, max(width, 800), y,
                fill=scanline_color, width=1
            )

    # ─── Standard Tkinter variant ─────────────────────────────────────────────

    def _build_tk(self) -> None:
        self.root = tk.Tk()
        self.root.title("GOA'ULD LINGUISTIC INTERFACE — SGC")
        self.root.geometry("1100x720")
        self.root.minsize(800, 550)
        self.root.configure(bg=C["bg_root"])

        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TScrollbar", background=C["bg_card"],
                        troughcolor=C["bg_panel"], arrowcolor=C["gold_dim"])

        self._build_header_tk()
        self._build_controls_tk()
        self._build_main_tk()
        self._build_statusbar_tk()
        self._update_status()

    def _build_header_tk(self) -> None:
        """SGC-Kommandoterminal Header (Tkinter-Fallback)."""
        hdr = tk.Frame(self.root, bg=C["bg_panel"], height=90)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        # Linke Chevron-Spalte
        chev_frame = tk.Frame(hdr, bg=C["bg_panel"])
        chev_frame.pack(side="left", padx=(10, 0))
        for i in range(7):
            tk.Label(chev_frame, text="◆", bg=C["bg_panel"], fg=C["chevron"],
                     font=("Courier", 8)).pack(pady=1)

        # Gate-Symbol
        tk.Label(hdr, text="⊕", bg=C["bg_panel"], fg=C["blue_gate"],
                 font=("Courier", 28)).pack(side="left", padx=(10, 0))

        # Zentrale Titel-Sektion
        tf = tk.Frame(hdr, bg=C["bg_panel"])
        tf.pack(side="left", padx=(10, 0), expand=True)

        tk.Label(tf, text="⊕", bg=C["bg_panel"], fg=C["blue_gate"],
                 font=("Courier", 28, "bold")).pack(anchor="n")
        tk.Label(tf, text="GOA'ULD LINGUISTIC INTERFACE",
                 bg=C["bg_panel"], fg=C["gold_bright"],
                 font=("Courier", 18, "bold")).pack(anchor="w")
        tk.Label(tf, text="SGC Xenolinguistics  ·  LEVEL 28",
                 bg=C["bg_panel"], fg=C["text_blue"],
                 font=("Courier", 9)).pack(anchor="w")

        # Rechte Status-Sektion
        rf = tk.Frame(hdr, bg=C["bg_panel"])
        rf.pack(side="right", padx=(10, 0))

        self._entry_count_var = tk.StringVar()
        tk.Label(rf, textvariable=self._entry_count_var,
                 bg=C["bg_panel"], fg=C["locked_bright"],
                 font=("Courier", 9, "bold")).pack(anchor="e")

        self._wormhole_var = tk.StringVar(value="◎  WORMHOLE ESTABLISHED")
        tk.Label(rf, textvariable=self._wormhole_var,
                 bg=C["bg_panel"], fg=C["sgc_green"],
                 font=("Courier", 10, "bold")).pack(anchor="e")

        src_text = ("◈ MD: " + Path(self._md_paths[0]).name[:25]
                    if self._md_paths else "◈ MD: KEIN WÖRTERBUCH")
        tk.Label(rf, text=src_text, bg=C["bg_panel"], fg=C["text_lo"],
                 font=("Courier", 8)).pack(anchor="e")

        tk.Label(hdr, text="⊕", bg=C["bg_panel"], fg=C["blue_dim"],
                 font=("Courier", 34, "bold")).pack(side="right", padx=(0, 10))

    def _build_controls_tk(self) -> None:
        """SGC-Eingabespalte (Tkinter-Fallback)."""
        ctrl = tk.Frame(self.root, bg=C["bg_panel"], height=80)
        ctrl.pack(fill="x", pady=(1, 0))
        ctrl.pack_propagate(False)

        # Zeile 1: EINGABE-Feld
        inp_frame = tk.Frame(ctrl, bg=C["bg_panel"])
        inp_frame.pack(fill="x", padx=14, pady=(8, 2))

        tk.Label(inp_frame, text="EINGABE:", bg=C["bg_panel"], fg=C["gold_dim"],
                 font=("Courier", 10, "bold")).pack(side="left", padx=(0, 8))
        tk.Label(inp_frame, text="◎", bg=C["bg_panel"], fg=C["orange"],
                 font=("Courier", 14)).pack(side="left", padx=(0, 4))

        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", self._on_search_change)
        self._entry = tk.Entry(
            inp_frame,
            textvariable=self._search_var,
            bg=C["bg_input"],
            fg=C["text_hi"],
            insertbackground=C["gold"],
            font=("Courier", 13),
            relief="flat",
            bd=0,
        )
        self._entry.pack(side="left", fill="x", expand=True, padx=(4, 4))
        self._entry.bind("<Escape>", lambda e: self._search_var.set(""))

        tk.Button(
            inp_frame,
            text="📂",
            bg=C["bg_card"],
            fg=C["text_mid"],
            activebackground=C["bg_hover"],
            activeforeground=C["text_hi"],
            font=("Courier", 10),
            relief="flat",
            bd=0,
            padx=8, pady=4,
            command=self._browse_md,
        ).pack(side="left", padx=(4, 0))

        # Zeile 2: Direction-Toggle + Buttons
        btn_frame = tk.Frame(ctrl, bg=C["bg_panel"])
        btn_frame.pack(fill="x", padx=14, pady=(2, 6))

        self._dir_var = tk.StringVar(value="de2goa")

        tk.Radiobutton(
            btn_frame,
            text="  DE/EN → Goa'uld  ",
            variable=self._dir_var,
            value="de2goa",
            command=self._on_direction_change,
            bg=C["bg_card"],
            fg=C["text_hi"],
            selectcolor=C["gold_dim"],
            activebackground=C["bg_hover"],
            activeforeground=C["gold_bright"],
            font=("Courier", 10),
            indicatoron=False,
            relief="flat",
            bd=0,
            padx=10, pady=6,
        ).pack(side="left", padx=(0, 2))

        tk.Radiobutton(
            btn_frame,
            text="  Goa'uld → DE/EN  ",
            variable=self._dir_var,
            value="goa2de",
            command=self._on_direction_change,
            bg=C["bg_card"],
            fg=C["text_hi"],
            selectcolor=C["gold_dim"],
            activebackground=C["bg_hover"],
            activeforeground=C["gold_bright"],
            font=("Courier", 10),
            indicatoron=False,
            relief="flat",
            bd=0,
            padx=10, pady=6,
        ).pack(side="left", padx=2)

        tk.Button(
            btn_frame,
            text="✕",
            bg=C["bg_card"],
            fg=C["gold_dim"],
            activebackground=C["bg_hover"],
            activeforeground=C["gold"],
            font=("Courier", 11),
            relief="flat",
            bd=0,
            padx=8, pady=4,
            command=lambda: self._search_var.set(""),
        ).pack(side="left", padx=(10, 0))

    def _build_main_tk(self) -> None:
        """SGC-Hauptbereich (Tkinter-Fallback)."""
        main = tk.Frame(self.root, bg=C["bg_root"])
        main.pack(fill="both", expand=True, pady=(1, 0))

        # Results panel (450px breit)
        left = tk.Frame(main, bg=C["bg_panel"], width=450)
        left.pack(side="left", fill="both")
        left.pack_propagate(False)

        tk.Label(left, text=f"  {GLYPH_SECTION} ERGEBNISSE",
                 bg=C["bg_panel"], fg=C["gold"],
                 font=("Courier", 10, "bold"), anchor="w").pack(
            fill="x", padx=6, pady=(6, 2))

        list_frame = tk.Frame(left, bg=C["bg_panel"])
        list_frame.pack(fill="both", expand=True)

        self._listbox = tk.Listbox(
            list_frame,
            bg=C["bg_panel"],
            fg=C["text_hi"],
            selectbackground=C["bg_select"],
            selectforeground=C["gold_bright"],
            activestyle="none",
            font=("Courier", 11),
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        sb = ttk.Scrollbar(list_frame, orient="vertical",
                           command=self._listbox.yview)
        self._listbox.configure(yscrollcommand=sb.set)
        self._listbox.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self._listbox.bind("<<ListboxSelect>>", self._on_listbox_select)
        self._tk_results: list[dict] = []

        # Detail panel
        right = tk.Frame(main, bg=C["bg_card"])
        right.pack(side="right", fill="both", expand=True, padx=(1, 0))

        tk.Label(right, text=f"  {GLYPH_SECTION} DETAILANSICHT",
                 bg=C["bg_card"], fg=C["gold"],
                 font=("Courier", 10, "bold"), anchor="w").pack(
            fill="x", padx=6, pady=(6, 2))

        detail_frame = tk.Frame(right, bg=C["bg_card"])
        detail_frame.pack(fill="both", expand=True)

        self._detail_text = tk.Text(
            detail_frame,
            bg=C["bg_card"],
            fg=C["text_hi"],
            font=("Courier", 11),
            wrap="word",
            relief="flat",
            bd=0,
            highlightthickness=0,
            state="disabled",
            cursor="arrow",
        )
        dsb = ttk.Scrollbar(detail_frame, orient="vertical",
                            command=self._detail_text.yview)
        self._detail_text.configure(yscrollcommand=dsb.set)
        self._detail_text.pack(side="left", fill="both", expand=True, padx=4)
        dsb.pack(side="right", fill="y")

        # Configure text tags
        self._detail_text.tag_configure("gold",
            font=("Courier", 13, "bold"), foreground=C["gold_bright"])
        self._detail_text.tag_configure("orange",
            font=("Courier", 11, "bold"), foreground=C["orange_bright"])
        self._detail_text.tag_configure("label",
            font=("Courier", 10, "bold"), foreground=C["text_blue"])
        self._detail_text.tag_configure("value",
            font=("Courier", 11), foreground=C["text_hi"])
        self._detail_text.tag_configure("source",
            font=("Courier", 9, "italic"), foreground=C["text_mid"])
        self._detail_text.tag_configure("sep",
            font=("Courier", 9), foreground=C["gold_dim"])
        self._detail_text.tag_configure("sep_blue",
            font=("Courier", 9), foreground=C["blue_gate"])
        self._detail_text.tag_configure("dim",
            font=("Courier", 9), foreground=C["text_lo"])
        self._detail_text.tag_configure("arrow",
            font=("Courier", 11), foreground=C["text_hi"])
        self._detail_text.tag_configure("bullet",
            font=("Courier", 11), foreground=C["text_hi"])
        self._detail_text.tag_configure("chevron_tag",
            font=("Courier", 10, "italic"), foreground=C["text_mid"])
        self._detail_text.tag_configure("kek",
            font=("Courier", 11), foreground=C["text_kek"])
        self._detail_text.tag_configure("locked",
            font=("Courier", 11, "bold"), foreground=C["locked_bright"])
        self._show_welcome_detail()

    def _build_statusbar_tk(self) -> None:
        bar = tk.Frame(self.root, bg=C["bg_panel"], height=20)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        self._status_var = tk.StringVar()
        tk.Label(bar, textvariable=self._status_var, bg=C["bg_panel"],
                 fg=C["text_mid"], font=("Courier", 9), anchor="w").pack(
            side="left", padx=10)

        tk.Label(bar, text=f"STARGATE  ·  Goa'uld Linguistic Interface  ·  v{__version__}",
                 bg=C["bg_panel"], fg=C["text_lo"], font=("Courier", 8)).pack(
            side="right", padx=10)

    # ─── Event Handlers ───────────────────────────────────────────────────────

    def _run_live_translation(self) -> None:
        """Execute live translation from the main search bar into the Übersetzer tab."""
        if not CTK_AVAILABLE or not hasattr(self, "_trans_output"):
            return

        text      = self._search_var.get().strip()
        direction = self._direction
        lang_pref = self._lang_pref

        if not text:
            for w in (self._trans_output, self._trans_token_text):
                w.configure(state="normal")
                w.delete("0.0", "end")
                w.configure(state="disabled")
            self._trans_status_lbl.configure(text="")
            return

        analysis  = self._analyzer.analyze(text, direction=direction,
                                           lang_pref=lang_pref)
        found_n   = sum(1 for t in analysis if t["found"])
        total_n   = sum(1 for t in analysis if not t.get("skipped"))  # exclude stop-words
        trans_str = self._analyzer.build_translation(
            analysis, direction=direction, mode=self._translation_mode,
        )

        # Translation output
        self._trans_output.configure(state="normal")
        self._trans_output.delete("0.0", "end")
        self._trans_output.insert("0.0", trans_str)
        self._trans_output.configure(state="disabled")

        # Status badge — farbcodierte Anzeige
        if found_n == total_n and total_n > 0:
            badge_icon = GLYPH_FOUND
            badge_color = C["sgc_green"]
            badge_text = f"{badge_icon}  {found_n}/{total_n} Token"
        elif found_n > 0:
            badge_icon = GLYPH_CHEVRON
            badge_color = C["orange"]
            badge_text = f"{badge_icon}  {found_n}/{total_n} Token"
        else:
            badge_icon = GLYPH_KEK
            badge_color = C["warning_red"]
            badge_text = f"{badge_icon}  0/{total_n} Token"

        self._trans_status_lbl.configure(
            text=badge_text,
            text_color=badge_color,
        )

        # Wormhole-Status im Header — farbcodierte Status-Anzeige
        if hasattr(self, "_wormhole_var"):
            if not text:
                self._wormhole_var.set("◎  STANDBY")
                self._wormhole_lbl.configure(text_color=C["text_mid"])
            elif found_n == total_n:
                self._wormhole_var.set(f"{GLYPH_FOUND}  WORMHOLE ESTABLISHED")
                self._wormhole_lbl.configure(text_color=C["sgc_green"])
            elif found_n > 0:
                self._wormhole_var.set(f"{GLYPH_CHEVRON}  DIALING  ({found_n}/{total_n})")
                self._wormhole_lbl.configure(text_color=C["orange"])
            else:
                self._wormhole_var.set(f"{GLYPH_KEK}  NO SIGNAL")
                self._wormhole_lbl.configure(text_color=C["warning_red"])

        # Token breakdown — verbesserte Tabelle mit Farbcodierung
        if direction == "goa2de":
            col_a_hdr, col_b_hdr = "GOA'ULD", "BEDEUTUNG (DE/EN)"
        else:
            col_a_hdr, col_b_hdr = f"EINGABE ({lang_pref.upper()})", "GOA'ULD"

        lines: list[str] = [
            f"\n  {col_a_hdr:<22}  {col_b_hdr}\n",
            f"  {'─' * 48}\n",
        ]

        for td in analysis:
            tok   = td["token"]
            found = td["found"]
            prim  = td["primary"]
            alts  = td["alternatives"]
            skipped = td.get("skipped", False)

            if skipped:
                reason = td.get("skip_reason", "Funktionswort")
                lines.append(f"  {GLYPH_CHEVRON}  {tok:<20}  ({reason}, Transferregel: ausgelassen)")
                lines.append("")
                continue

            t_icon = GLYPH_LOCKED if found else GLYPH_KEK

            if found and prim:
                if direction == "de2goa":
                    # col_a = Eingabe, col_b = Goa'uld
                    result_word = prim["goauld"].strip()
                    lines.append(f"  {t_icon}  {tok:<20}  {result_word}")
                    # Secondary-Alternativen aus YAML — respektiert lang_pref
                    # (EN-User: EN-Map zuerst; DE-User: DE-Map zuerst).
                    sec_alts = self._get_secondary_alts(tok, result_word)
                    if sec_alts:
                        alt_str = ", ".join(sec_alts[:3])
                        lines.append(f"       auch: {alt_str}")
                else:
                    # col_a = Goa'uld, col_b = Deutsche Bedeutung
                    best = prim
                    for a in alts:
                        if a.get("lang") == "de" and prim.get("lang") != "de":
                            best = a
                            break
                    mea = re.split(r"[;—]", best["meaning"])[0].strip()[:50]
                    lines.append(f"  {t_icon}  {tok:<20}  {mea}")

                # Source + confidence
                src = prim.get("source", "")
                confidence = prim.get("confidence") or td.get("confidence")
                meta_bits = []
                if src and src != "DE_MAP":
                    meta_bits.append(str(src))
                if confidence is not None:
                    try:
                        meta_bits.append(f"Confidence {float(confidence):.0%}")
                    except (TypeError, ValueError):
                        pass
                if meta_bits:
                    lines.append(f"       [{' · '.join(meta_bits)}]")

                # Alternativen
                if alts:
                    for a in alts[:2]:
                        if direction == "de2goa":
                            a_out = a["goauld"].split("/")[0].strip()
                        else:
                            a_out = re.split(r"[;—]", a["meaning"])[0].strip()[:36]
                        lines.append(f"       {GLYPH_ARROW}  Alt: {a_out}")
            else:
                lines.append(f"  {GLYPH_KEK}  {tok:<20}  — nicht gefunden")
                # DE/EN→Goa'uld: Fuzzy-Vorschläge aus der gewählten Primary-Map
                if direction == "de2goa":
                    suggestion_map = _maps.PRIMARY_GOAULD_MAPS.get(lang_pref, {}) or _maps.DE_GOAULD_MAP
                    close = difflib.get_close_matches(
                        normalize_lookup(tok), suggestion_map.keys(), n=2, cutoff=0.6)
                    for c in close:
                        lines.append(f"       {GLYPH_CHEVRON}  Meinten Sie: {c} → {suggestion_map[c]}")
                else:
                    sug = self._engine.search(tok, direction=direction,
                                              max_results=2, lang_pref=lang_pref)
                    for s in sug:
                        s_out = re.split(r"[;—]", s["meaning"])[0].strip()[:36]
                        lines.append(f"       {GLYPH_CHEVRON}  Ähnlich: {s_out}")

            lines.append("")

        self._trans_token_text.configure(state="normal")
        self._trans_token_text.delete("0.0", "end")
        self._trans_token_text.insert("0.0", "\n".join(lines))
        self._trans_token_text.configure(state="disabled")

    def _toggle_lang_pref(self) -> None:
        """Wechselt zwischen Deutsch- und Englisch-Priorisierung."""
        self._lang_pref = "en" if self._lang_pref == "de" else "de"
        if CTK_AVAILABLE:
            if self._lang_pref == "de":
                self._lang_btn_var.set("🇩🇪 DE")
                self._lang_btn.configure(fg_color=C["locked_dim"],
                                          text_color=C["locked_bright"])
            else:
                self._lang_btn_var.set("🇬🇧 EN")
                self._lang_btn.configure(fg_color=C["blue_mid"],
                                          text_color=C["blue_bright"])
        self._do_search()
        if CTK_AVAILABLE and hasattr(self, "_trans_output"):
            self._run_live_translation()

    def _on_mode_change(self, label: str) -> None:
        """Wechselt den Ausgabe-Modus für Live-Übersetzung und Debrief."""
        label_to_value = getattr(self, "_mode_label_to_value", {})
        self._translation_mode = label_to_value.get(label, "extended")
        self._do_search()
        if CTK_AVAILABLE and hasattr(self, "_trans_output"):
            self._run_live_translation()

    def _on_direction_change(self, *_) -> None:
        if CTK_AVAILABLE:
            # CTK-SegmentedButton speichert das Label als Var-Wert, nicht
            # "de2goa"/"goa2de". Richtung aus Label-Struktur ableiten:
            # was VOR dem Pfeil steht ist die Quellsprache.
            val = self._dir_var.get()
            left, _, _right = val.partition("→")
            self._direction = "goa2de" if "Goa'uld" in left else "de2goa"
        else:
            # Tk-Radio speichert direkt "de2goa"/"goa2de" als value
            self._direction = self._dir_var.get()
        self._do_search()
        if CTK_AVAILABLE and hasattr(self, "_trans_output"):
            self._run_live_translation()

    def _on_search_change(self, *_) -> None:
        # Debounce: warte 160 ms nach letzter Änderung
        if self._search_after_id:
            self.root.after_cancel(self._search_after_id)
        self._search_after_id = self.root.after(160, self._on_search_debounced)

    def _on_search_debounced(self) -> None:
        """Fires after debounce — runs search AND live translation simultaneously."""
        self._do_search()
        if CTK_AVAILABLE:
            self._run_live_translation()

    def _do_search(self) -> None:
        query = self._search_var.get().strip()
        if not query:
            self._sentence_mode = False
            self._display_results([])
            return

        # DE/EN→Goa'uld: kompletten Satz direkt in der sprachspezifischen YAML-Map nachschlagen
        if self._direction == "de2goa":
            query_key = normalize_lookup(query)
            lang_order = [self._lang_pref, "de" if self._lang_pref == "en" else "en"]
            for lang in lang_order:
                direct = _maps.PRIMARY_GOAULD_MAPS.get(lang, {}).get(query_key)
                if direct:
                    self._sentence_mode = False
                    self._display_results([{
                        "goauld":  direct,
                        "meaning": query,
                        "section": "Direktübersetzung",
                        "source":  f"{lang.upper()}_PRIMARY_MAP",
                        "lang":    lang,
                        "confidence": 0.94,
                    }])
                    return

        if self._analyzer.is_sentence(query):
            self._sentence_mode = True
            phrase_hit = self._analyzer._exact_engine_matches(
                query, direction=self._direction, lang_pref=self._lang_pref,
            )
            analysis = self._analyzer.analyze(query, direction=self._direction,
                                              lang_pref=self._lang_pref)
            self._display_sentence(analysis, query, phrase_hit[0] if phrase_hit else None)
        else:
            self._sentence_mode = False
            results = self._engine.search(query, direction=self._direction,
                                          lang_pref=self._lang_pref)
            self._display_results(results)

    def _display_results(self, results: list[dict]) -> None:
        if CTK_AVAILABLE:
            self._display_results_ctk(results)
        else:
            self._display_results_tk(results)

    def _display_sentence(self, analysis: list[dict], query: str,
                          phrase_hit: Optional[dict]) -> None:
        if CTK_AVAILABLE:
            self._display_sentence_ctk(analysis, query, phrase_hit)
        else:
            self._display_sentence_tk(analysis, query, phrase_hit)

    def _display_results_ctk(self, results: list[dict]) -> None:
        """SGC Intel-Feed — nummerierte Zeilen mit Goa'uld-Term, Bedeutung, Quelle.

        v0.2.5 Fix: Ersetzt das alte Card-Layout (wraplength-Hardcodes) durch
        eine saubere 4-Spalten-Grid-Zeile (Nr / Goa'uld / Meaning / Score) —
        dadurch verschwindet das Spalten-Abschneiden bei schmalem Paned-Panel.
        """
        # Clear old rows
        for row in self._result_rows:
            row.destroy()
        self._result_rows.clear()

        if not results:
            msg = ctk.CTkLabel(
                self._result_scroll,
                text=f"  {GLYPH_KEK}  KEIN EINTRAG GEFUNDEN\n     TEK'MA'TE…",
                font=("Courier", 11, "bold"),
                text_color=C["text_lo"],
                anchor="w",
                justify="left",
            )
            msg.grid(row=0, column=0, sticky="ew", padx=8, pady=20)
            self._result_rows.append(msg)
            self._update_status(len(results))
            return

        for idx, entry in enumerate(results):
            # Zeilen-Frame mit Border-Left-Accent (statt Full-Border-Card)
            row = ctk.CTkFrame(
                self._result_scroll,
                fg_color=C["bg_panel"],
                border_width=0,
                corner_radius=0,
                height=42,
            )
            row.grid(row=idx, column=0, sticky="ew", padx=0, pady=1)
            row.grid_propagate(False)
            # 4-Spalten-Grid:  [NR 30px] [GOA'ULD 120px] [MEANING flex] [SOURCE 28px-flex]
            row.columnconfigure(0, weight=0, minsize=30)
            row.columnconfigure(1, weight=0, minsize=120)
            row.columnconfigure(2, weight=1, minsize=80)
            row.columnconfigure(3, weight=0, minsize=44)

            # Border-Left-Accent (ersetzt Card-Border)
            score = entry.get("score", 0)
            if score >= 90:
                accent = C["phosphor_grn"]
            elif score >= 60:
                accent = C["gold"]
            else:
                accent = C["text_mid"]
            accent_strip = ctk.CTkFrame(row, fg_color=accent, corner_radius=0, width=3)
            accent_strip.grid(row=0, column=0, rowspan=2, sticky="nsw", padx=(0, 0))

            # [NR]
            nr_lbl = ctk.CTkLabel(
                row,
                text=f"{idx+1:02d}",
                font=("Courier", 10),
                text_color=C["mil_text_dim"],
                anchor="w",
                width=28,
            )
            nr_lbl.grid(row=0, column=0, sticky="w", padx=(8, 0), pady=(6, 0))

            # [GOA'ULD] — gold, bold, eigene Spalte
            goauld_text = entry["goauld"]
            if len(goauld_text) > 16:
                goauld_text = goauld_text[:14] + "…"
            goauld_lbl = ctk.CTkLabel(
                row,
                text=goauld_text,
                font=("Courier", 12, "bold"),
                text_color=C["gold_bright"],
                anchor="w",
            )
            goauld_lbl.grid(row=0, column=1, sticky="w", padx=(2, 6), pady=(6, 0))

            # [MEANING] — flex-spalte mit wraplength basierend auf Panel-Breite
            meaning = entry["meaning"]
            if len(meaning) > 48:
                meaning = meaning[:46] + "…"
            meaning_lbl = ctk.CTkLabel(
                row,
                text=meaning,
                font=("Courier", 10),
                text_color=C["text_hi"],
                anchor="w",
            )
            meaning_lbl.grid(row=0, column=2, sticky="w", padx=(2, 6), pady=(6, 0))

            # [SCORE]
            score_color = C["phosphor_grn"] if score >= 90 else (
                C["gold"] if score >= 60 else C["text_lo"]
            )
            score_lbl = ctk.CTkLabel(
                row,
                text=f"{score}%",
                font=("Courier", 9),
                text_color=score_color,
                anchor="e",
                width=40,
            )
            score_lbl.grid(row=0, column=3, sticky="e", padx=(0, 8), pady=(6, 0))

            # Zweite Zeile: Section-Tag (klein, gedämpft)
            sec = entry.get("section", "")
            src = entry.get("source", "")
            tag_bits = []
            if sec:
                tag_bits.append(sec[:20])
            if src and src not in ("DE_MAP",):
                src_short = src[:24] + "…" if len(src) > 24 else src
                tag_bits.append(src_short)
            tag_text = "  ·  ".join(tag_bits) if tag_bits else ""

            tag_lbl = ctk.CTkLabel(
                row,
                text=tag_text,
                font=("Courier", 8),
                text_color=C["text_lo"],
                anchor="w",
            )
            tag_lbl.grid(row=1, column=1, columnspan=3, sticky="w",
                         padx=(2, 6), pady=(0, 4))

            # Click binding: gesamte Zeile selektierbar
            def _select(e, entry=entry, row=row, accent_strip=accent_strip):
                for r in self._result_rows:
                    if isinstance(r, ctk.CTkFrame):
                        r.configure(fg_color=C["bg_panel"])
                row.configure(fg_color=C["bg_select"])
                self._show_detail(entry)

            for w in (row, nr_lbl, goauld_lbl, meaning_lbl, score_lbl, tag_lbl):
                w.bind("<Button-1>", _select)

            self._result_rows.append(row)

        self._update_status(len(results))

        # Auto-select first result
        if results:
            self._result_rows[0].configure(fg_color=C["bg_select"])
            self._show_detail(results[0])

    def _display_results_tk(self, results: list[dict]) -> None:
        """SGC Card-basierte Ergebnisliste (Tkinter-Fallback)."""
        self._listbox.delete(0, "end")
        self._tk_results = results
        if not results:
            self._listbox.insert("end", f"  {GLYPH_KEK}  Kein Eintrag gefunden.  Tek'ma'te…")
            self._update_status(0)
            return
        for e in results:
            score = e.get("score", 0)
            icon = GLYPH_FOUND if score >= 90 else GLYPH_BULLET
            goa = e["goauld"][:28]
            mea = e["meaning"][:36]
            sec = e.get("section", "")[:12]
            self._listbox.insert("end", f"  {icon}  {goa:<30}  {mea}  [{sec}]")
        self._update_status(len(results))
        self._listbox.selection_set(0)
        self._show_detail(results[0])

    def _display_sentence_ctk(self, analysis: list[dict], query: str,
                               phrase_hit: Optional[dict]) -> None:
        """CTK results panel in sentence mode."""
        for row in self._result_rows:
            row.destroy()
        self._result_rows.clear()

        translation = self._analyzer.build_translation(
            analysis, direction=self._direction, mode=self._translation_mode,
        )
        found_count = sum(1 for t in analysis if t["found"] and not t.get("skipped"))
        total_count = sum(1 for t in analysis if not t.get("skipped"))

        # Header card: full translation
        hdr_card = ctk.CTkFrame(self._result_scroll, fg_color=C["bg_sentence"],
                                corner_radius=6)
        hdr_card.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 6))
        hdr_card.columnconfigure(0, weight=1)

        ctk.CTkLabel(hdr_card,
                     text=f"  {GLYPH_GATE}  SATZANALYSE",
                     font=("Courier", 10, "bold"),
                     text_color=C["blue_bright"], anchor="w",
                     ).grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 2))

        ctk.CTkLabel(hdr_card,
                     text=f"  {query}",
                     font=("Courier", 12, "bold"),
                     text_color=C["gold_bright"], anchor="w",
                     ).grid(row=1, column=0, sticky="ew", padx=8, pady=1)

        ctk.CTkLabel(hdr_card,
                     text=f"  {GLYPH_ARROW}  {translation}",
                     font=("Courier", 11),
                     text_color=C["text_hi"], anchor="w", wraplength=310,
                     ).grid(row=2, column=0, sticky="ew", padx=8, pady=1)

        ctk.CTkLabel(hdr_card,
                     text=f"  {found_count}/{total_count} Token erkannt",
                     font=("Courier", 8),
                     text_color=C["locked_bright"] if found_count == total_count
                     else C["orange"], anchor="w",
                     ).grid(row=3, column=0, sticky="ew", padx=8, pady=(1, 6))

        def _click_hdr(e):
            for r in self._result_rows:
                if isinstance(r, ctk.CTkFrame):
                    r.configure(fg_color=C["bg_sentence"] if r is hdr_card else C["bg_card"])
            hdr_card.configure(fg_color=C["bg_select"])
            self._show_sentence_detail(analysis, query, phrase_hit)

        hdr_card.bind("<Button-1>", _click_hdr)
        self._result_rows.append(hdr_card)

        # Per-token cards
        for idx, token_data in enumerate(analysis):
            tok = token_data["token"]
            found = token_data["found"]
            primary = token_data["primary"]

            tok_color = C["bg_card"]
            row = ctk.CTkFrame(self._result_scroll, fg_color=tok_color, corner_radius=4)
            row.grid(row=idx + 1, column=0, sticky="ew", padx=4, pady=2)
            row.columnconfigure(0, weight=1)

            icon = GLYPH_LOCKED if found else GLYPH_KEK
            _icon_color = C["locked_bright"] if found else C["text_kek"]
            tok_label_color = C["gold_bright"] if found else C["text_mid"]

            ctk.CTkLabel(row,
                         text=f"  {icon}  {tok}",
                         font=("Courier", 12, "bold"),
                         text_color=tok_label_color, anchor="w",
                         ).grid(row=0, column=0, sticky="ew", padx=6, pady=(5, 1))

            if found and primary:
                short_meaning = re.split(r"[;—]", primary["meaning"])[0].strip()
                if len(short_meaning) > 60:
                    short_meaning = short_meaning[:57] + "…"
                ctk.CTkLabel(row,
                             text=f"    {GLYPH_ARROW}  {short_meaning}",
                             font=("Courier", 10),
                             text_color=C["text_hi"], anchor="w",
                             ).grid(row=1, column=0, sticky="ew", padx=6, pady=1)

                n_alt = len(token_data["alternatives"])
                ctk.CTkLabel(row,
                             text=f"    [{primary['section']}]  +{n_alt} Alternativen",
                             font=("Courier", 8),
                             text_color=C["gold_dim"], anchor="w",
                             ).grid(row=2, column=0, sticky="ew", padx=6, pady=(0, 5))
            else:
                ctk.CTkLabel(row,
                             text=f"    {GLYPH_KEK}  nicht im Vokabular",
                             font=("Courier", 10),
                             text_color=C["text_kek"], anchor="w",
                             ).grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 5))

            def _select_token(e, td=token_data, r=row):
                for rr in self._result_rows:
                    if isinstance(rr, ctk.CTkFrame):
                        rr.configure(fg_color=C["bg_sentence"] if rr is self._result_rows[0]
                                     else C["bg_card"])
                r.configure(fg_color=C["bg_select"])
                if td["found"] and td["primary"]:
                    self._show_detail(td["primary"])
                else:
                    self._show_sentence_detail(analysis, query, phrase_hit)

            row.bind("<Button-1>", _select_token)
            self._result_rows.append(row)

        self._update_status(found_count, mode="sentence", total_tokens=total_count)
        # Auto-show sentence detail
        self._show_sentence_detail(analysis, query, phrase_hit)

    def _display_sentence_tk(self, analysis: list[dict], query: str,
                              phrase_hit: Optional[dict]) -> None:
        """Tkinter results panel in sentence mode."""
        self._listbox.delete(0, "end")
        self._tk_results = []
        translation = self._analyzer.build_translation(
            analysis, direction=self._direction, mode=self._translation_mode,
        )
        found_count = sum(1 for t in analysis if t["found"] and not t.get("skipped"))

        self._listbox.insert("end", f"  {GLYPH_GATE} SATZ: {query[:35]}")
        self._listbox.insert("end", f"  {GLYPH_ARROW} {translation[:50]}")
        self._listbox.insert("end", f"  {'─' * 40}")

        for td in analysis:
            icon = GLYPH_LOCKED if td["found"] else GLYPH_KEK
            mea = ""
            if td["found"] and td["primary"]:
                mea = re.split(r"[;—]", td["primary"]["meaning"])[0].strip()[:30]
            self._listbox.insert("end", f"  {icon} {td['token']:<16} {mea}")
            self._tk_results.append(td)

        self._update_status(found_count, mode="sentence", total_tokens=len(analysis))
        self._show_sentence_detail(analysis, query, phrase_hit)

    def _on_listbox_select(self, _) -> None:
        sel = self._listbox.curselection()
        if sel and self._tk_results:
            idx = sel[0]
            if idx < len(self._tk_results):
                self._show_detail(self._tk_results[idx])

    # ─── Detail View ──────────────────────────────────────────────────────────

    def _show_welcome_detail(self) -> None:
        total = len(self._engine.entries)
        de_map_count = len(_maps.DE_GOAULD_MAP)
        if self._md_paths:
            src = "  +  ".join(Path(p).name for p in self._md_paths)
        else:
            src = "Kein Wörterbuch geladen"
        welcome = (
            "\n"
            "╔══════════════════════════════════════════════╗\n"
            f"║   GOA'ULD LINGUISTIC INTERFACE  v{__version__:<11}║\n"
            "║   SGC Xenolinguistics Division               ║\n"
            "║   Stargate Command  ·  LEVEL 28             ║\n"
            "╚══════════════════════════════════════════════╝\n\n"
            f"  Wörterbuch-Einträge:  {total}\n"
            f"  DE→Goa'uld direkt:   {de_map_count} Ausdrücke\n"
            f"  Quelle:  {src}\n\n"
            "  ═══════════════════════════════════════════\n\n"
            "  HAUPTFUNKTION: DEUTSCH → GOA'ULD\n\n"
            "  Tippe einen deutschen Begriff oder Satz in\n"
            "  die Suchleiste. Der Übersetzer findet das\n"
            "  passende Goa'uld-Wort.\n\n"
            "  BEISPIELE:\n"
            '    "Ich sterbe frei"  →  Dal shakka mel\n'
            '    "Verräter"         →  Shol\'va\n'
            '    "Halt"             →  Hol\n'
            '    "Ich bin kein Jaffa"  →  Kel nok shree Jaffa\n'
            '    "Oh mein Gott"     →  Mak lo onak\n'
            '    "Angriff"          →  Tal shak\n\n'
            "  ─────────────────────────────────────────\n\n"
            "  GOA'ULD → DEUTSCH  (zweite Richtung)\n\n"
            '    "Jaffa, kree!"    →  Achtung, Krieger!\n'
            '    "Shol\'va"         →  Verräter\n'
            '    "Tek\'ma\'te"       →  Meister, gut getroffen\n'
            '    "Dal shakka mel"  →  Ich sterbe frei!\n'
            '    "Chappa\'ai"       →  Sternentor\n\n'
            "  ─────────────────────────────────────────\n\n"
            "  TABS:\n"
            "    ◈ Detail      — Wort-Detailansicht\n"
            "    ⊕ Satzanalyse — Token-für-Token Analyse\n"
            "    ⚡ Übersetzer  — Live-Übersetzung\n\n"
            "  ─────────────────────────────────────────\n\n"
            '  "Shel kek nem ron."  —  Widerstandsparole\n'
            "  der Freien Jaffa. Bedeutung: Ich sterbe frei.\n\n"
            "  ✦  Tek'ma'te. Jaffa, kree!  ✦\n"
        )
        self._write_detail(welcome)

    def _show_detail(self, entry: dict) -> None:
        """SGC Detail-Panel mit klaren Sektionen: ENTRY, BEDEUTUNG, QUELLE, GRAMMATIK, ALTERNATIVEN."""
        self._selected_entry = entry
        sep   = "─" * 52
        sep_s = "┄" * 52

        # --- Alternatives: other entries with the same or similar Goa'uld term ---
        goa_root = re.split(r"[/(!'\s]", entry["goauld"])[0].strip()
        all_matches = self._engine.search(goa_root, direction="goa2de", max_results=10)
        alternatives = [r for r in all_matches
                        if r is not entry
                        and r["goauld"].lower() != entry["goauld"].lower()][:4]

        # Semantic variants: other entries with similar meaning
        mean_root = re.split(r"[;—,(]", entry["meaning"])[0].strip()[:20]
        mean_matches = self._engine.search(mean_root, direction="de2goa", max_results=6)
        semantic = [r for r in mean_matches
                    if r is not entry
                    and r["goauld"].lower() != entry["goauld"].lower()
                    and r not in alternatives][:3]

        # --- Grammar analysis ---
        gl = entry["goauld"].lower()
        tips: list[str] = []
        if "'" in entry["goauld"]:
            tips.append(
                f"  {GLYPH_GATE}  GLOTTALSTOPP: Das Apostroph kennzeichnet einen harten\n"
                f"     Stimmeinsatz — charakteristisch für Goa'uld.")
        if gl.endswith("ia"):
            tips.append(f"  {GLYPH_GATE}  SUFFIX -ia = Verneinung (»nicht«)")
        if gl.endswith("k") and len(gl) > 2:
            tips.append(f"  {GLYPH_GATE}  SUFFIX -k kann »sein / ist« bedeuten")
        if gl.endswith("p") and len(gl) > 2:
            tips.append(f"  {GLYPH_GATE}  SUFFIX -p = Plural-Markierung")
        if gl.startswith("kree"):
            tips.append(f"  {GLYPH_GATE}  KREE-KOMPOSITA: Bedeutung stark kontextabhängig")
        if "tok" in gl:
            tips.append(f"  {GLYPH_GATE}  Wurzel TOK = »gegen, widerstehen«")
        if "kek" in gl:
            tips.append(f"  {GLYPH_GATE}  Wurzel KEK = »Tod / Schwäche«")

        # --- Build text mit Sektionen ---
        lines = [
            "",
            f"  {GLYPH_GATE}  ENTRY DETAIL",
            f"  {sep}",
            "",
            f"  {GLYPH_LOCKED}  {entry['goauld']}",
            "",
        ]

        # BEDEUTUNG Sektion
        lines += [f"  {sep}", ""]
        lines.append("  BEDEUTUNG")
        lines.append("")

        full_meaning = entry["meaning"]
        meaning_parts = re.split(r"\s*([;—])\s*", full_meaning)
        if len(meaning_parts) == 1:
            lines.append(f"    {full_meaning}")
        else:
            first = True
            i = 0
            while i < len(meaning_parts):
                part = meaning_parts[i]
                _sep_char = ""
                if i + 1 < len(meaning_parts) and meaning_parts[i + 1] in (";", "—"):
                    _sep_char = meaning_parts[i + 1]
                    i += 2
                else:
                    i += 1
                if part.strip():
                    prefix = f"    {GLYPH_BULLET}  " if not first else "    "
                    lines.append(f"{prefix}{part.strip()}")
                    first = False
        lines += ["", f"  {sep}", ""]

        # QUELLE / EPISODE Sektion
        lines.append("  QUELLE")
        lines.append("")
        if entry.get("section"):
            sec = entry["section"]
            sec_icon = "◆" if "Kanon" in sec else "◈" if "Fanon" in sec else "▸"
            lines.append(f"    {sec_icon}  SEKTION     {sec}")
        if entry.get("source"):
            lines.append(f"    ◈  EPISODE     {entry['source']}")
        if not entry.get("section") and not entry.get("source"):
            lines.append("    —  Keine Quelle verfügbar")
        lines += ["", f"  {sep}", ""]

        # GRAMMATIK & LINGUISTIK Sektion
        if tips:
            lines.append("  GRAMMATIK & LINGUISTIK")
            lines.append("")
            for t in tips:
                lines.append(t)
            lines += ["", f"  {sep}", ""]

        # ALTERNATIVEN Sektion
        if alternatives:
            lines.append("  ALTERNATIVEN")
            lines.append("")
            for r in alternatives:
                goa = r["goauld"][:26]
                mea = re.split(r"[;—]", r["meaning"])[0].strip()[:40]
                sec = f"[{r['section'][:14]}]" if r.get("section") else ""
                lines.append(f"    ▸  {goa:<28}  {mea}")
                if sec:
                    lines.append(f"       {sec}")
            lines += ["", f"  {sep_s}", ""]

        # SEMANTISCH VERWANDT Sektion
        if semantic:
            lines.append("  SEMANTISCH VERWANDT")
            lines.append("")
            for r in semantic:
                goa = r["goauld"][:26]
                mea = re.split(r"[;—]", r["meaning"])[0].strip()[:38]
                lines.append(f"    {GLYPH_GATE}  {goa:<28}  {mea}")
            lines += ["", f"  {sep}", ""]

        lines.append(f"  {GLYPH_STAR}  Tek'ma'te.  {GLYPH_STAR}")
        lines.append("")

        self._write_detail("\n".join(lines))

    def _show_sentence_detail(self, analysis: list[dict], query: str,
                               phrase_hit: Optional[dict]) -> None:
        """Vollständige Satzanalyse in der Detailansicht."""
        sep   = "═" * 52
        sep_s = "─" * 52
        translation = self._analyzer.build_translation(
            analysis, direction=self._direction, mode=self._translation_mode,
        )
        found_count = sum(1 for t in analysis if t["found"] and not t.get("skipped"))
        total_count = sum(1 for t in analysis if not t.get("skipped"))

        lines = [
            "",
            f"  {GLYPH_GATE}  SATZANALYSE",
            "",
            f"  {sep}",
            "",
            "  EINGABE",
            f"    {query}",
            "",
            "  WÖRTLICHE ÜBERSETZUNG",
            f"    {translation}",
            "",
        ]

        # If there's a direct phrase match in the dictionary, highlight it
        if phrase_hit:
            lines += [
                f"  {sep_s}",
                "",
                f"  {GLYPH_LOCKED}  DIREKTTREFFER IM WÖRTERBUCH",
                "",
                f"    {GLYPH_ARROW}  {phrase_hit['meaning']}",
                f"    Sektion: {phrase_hit.get('section', '—')}  ·  "
                f"Quelle: {phrase_hit.get('source', '—')}",
                "",
            ]

        lines += [
            f"  {sep}",
            "",
            f"  TOKEN-AUFSCHLÜSSELUNG  "
            f"({found_count}/{total_count} erkannt)",
            "",
        ]

        for i, td in enumerate(analysis):
            tok   = td["token"]
            found = td["found"]
            prim  = td["primary"]
            alts  = td["alternatives"]

            token_icon = GLYPH_LOCKED if found else GLYPH_KEK
            lines += [
                f"  {sep_s}",
                "",
                f"  {token_icon}  TOKEN {i + 1}:  {tok.upper()}",
                "",
            ]

            if td.get("skipped"):
                reason = td.get("skip_reason", "Funktionswort")
                lines.append(f"    {GLYPH_CHEVRON}  Transferregel: {reason} ausgelassen.")
                lines.append("")
                continue

            if found and prim:
                # Primary meaning — structured display
                full = prim["meaning"]
                parts_m = re.split(r"\s*[;—]\s*", full)
                lines.append("  PRIMÄRE BEDEUTUNG")
                lines.append("")
                for j, part in enumerate(parts_m):
                    part = part.strip()
                    if not part:
                        continue
                    prefix = f"    {GLYPH_BULLET}  " if j > 0 else "    "
                    lines.append(f"{prefix}{part}")
                lines.append("")

                meta = []
                if prim.get("section"):
                    meta.append(f"Sektion: {prim['section']}")
                if prim.get("source"):
                    meta.append(f"Quelle: {prim['source']}")
                if prim.get("tier"):
                    meta.append(f"Tier: {prim['tier']}")
                confidence = prim.get("confidence") or td.get("confidence")
                if confidence is not None:
                    try:
                        meta.append(f"Confidence: {float(confidence):.0%}")
                    except (TypeError, ValueError):
                        pass
                if meta:
                    lines.append(f"    {'  ·  '.join(meta)}")
                    lines.append("")

                # Secondary-Alternativen aus YAML (nur bei DE/EN → Goa'uld):
                # polysemische Quellbegriffe mit mehreren Goa'uld-Übersetzungen.
                # Der Helper prüft beide Sprachmaps gemäß lang_pref.
                if self._direction == "de2goa":
                    sec_alts = self._get_secondary_alts(
                        tok, prim.get("goauld", "")
                    )
                    if sec_alts:
                        lines.append("  AUCH")
                        lines.append("")
                        for sa in sec_alts[:5]:
                            lines.append(f"    {GLYPH_ARROW}  {sa}")
                        lines.append("")

                # Alternatives
                if alts:
                    lines.append("  ALTERNATIVEN")
                    lines.append("")
                    for alt in alts:
                        alt_goa  = alt["goauld"][:24]
                        alt_mea  = re.split(r"[;—]", alt["meaning"])[0].strip()[:42]
                        alt_src  = alt.get("source", "")[:16]
                        lines.append(f"    {GLYPH_ARROW}  {alt_goa:<26}  {alt_mea}")
                        if alt_src:
                            lines.append(f"                              [{alt_src}]")
                    lines.append("")
            else:
                lines.append(f"    {GLYPH_KEK}  Kein Eintrag gefunden.")
                lines.append("")
                # Fuzzy suggestions
                suggestions = self._engine.search(tok, direction=self._direction,
                                                  max_results=3, fuzzy_threshold=0.3)
                if suggestions:
                    lines.append("  ÄHNLICHE BEGRIFFE")
                    lines.append("")
                    for s in suggestions:
                        lines.append(f"    {GLYPH_CHEVRON}  {s['goauld']:<22}  "
                                     f"{re.split(chr(59), s['meaning'])[0].strip()[:36]}")
                    lines.append("")

        lines += [
            f"  {sep}",
            "",
            f"  {GLYPH_STAR}  Kree!  {GLYPH_STAR}",
            "",
        ]
        self._write_detail("\n".join(lines), target="sentence")

    def _write_detail(self, text: str, target: str = "detail") -> None:
        """Render text into a detail panel textbox.
        target: 'detail' → self._detail_text, 'sentence' → self._sentence_text
        """
        if CTK_AVAILABLE:
            widget = (self._sentence_text if target == "sentence"
                      else self._detail_text)
            widget.configure(state="normal")
            widget.delete("0.0", "end")
            widget.insert("0.0", text)
            widget.configure(state="disabled")
            # Switch tab
            if target == "sentence":
                self._tabs.set(TAB_DEBRIEF)
            else:
                self._tabs.set(TAB_BRIEFING)
        else:
            self._detail_text.configure(state="normal")
            self._detail_text.delete("1.0", "end")
            for line in text.split("\n"):
                stripped = line.strip()
                if stripped.startswith((GLYPH_LOCKED, GLYPH_GATE, GLYPH_FOUND, GLYPH_SECTION)):
                    self._detail_text.insert("end", line + "\n", "gold")
                elif stripped.startswith(GLYPH_KEK):
                    self._detail_text.insert("end", line + "\n", "kek")
                elif stripped.startswith(("BEDEUTUNG", "PRIMÄRE", "WÖRTLICHE", "EINGABE")):
                    self._detail_text.insert("end", line + "\n", "orange")
                elif stripped.startswith(("SEKTION", "EPISODE", "GRAMMATIK", "VERWANDTE",
                                          "SEMANTISCH", "ÄHNLICHE", "ALTERNATIVEN",
                                          "TOKEN ", "SATZANALYSE", "DIREKTTREFFER",
                                          "TOKEN-AUFSCHLÜSSELUNG")):
                    self._detail_text.insert("end", line + "\n", "label")
                elif "═" * 4 in stripped:
                    self._detail_text.insert("end", line + "\n", "sep_blue")
                elif "─" * 4 in stripped or "┄" * 4 in stripped:
                    self._detail_text.insert("end", line + "\n", "sep")
                elif stripped.startswith(GLYPH_ARROW):
                    self._detail_text.insert("end", line + "\n", "arrow")
                elif stripped.startswith(GLYPH_BULLET):
                    self._detail_text.insert("end", line + "\n", "bullet")
                elif stripped.startswith(GLYPH_CHEVRON):
                    self._detail_text.insert("end", line + "\n", "chevron_tag")
                elif stripped.startswith(("✦", "╔", "║", "╚")):
                    self._detail_text.insert("end", line + "\n", "dim")
                elif stripped.startswith("["):
                    self._detail_text.insert("end", line + "\n", "source")
                else:
                    self._detail_text.insert("end", line + "\n", "value")
            self._detail_text.configure(state="disabled")

    # ─── Datei-Browser ────────────────────────────────────────────────────────

    def _browse_md(self) -> None:
        path = filedialog.askopenfilename(
            title="Markdown-Wörterbuch auswählen",
            filetypes=[("Markdown-Dateien", "*.md"), ("Alle Dateien", "*.*")],
        )
        if not path:
            return
        new_entries = parse_markdown_dictionary(path)
        if not new_entries:
            if TK_AVAILABLE:
                messagebox.showwarning(
                    "Keine Einträge",
                    f"In der Datei wurden keine Goa'uld-Einträge gefunden:\n{path}",
                )
            return

        # Determine language by filename heuristic
        # DE: Wörterbuch, Neologikum, deutsch, de_, _de., vollständige
        # EN: Dictionary, Fictionary, and anything else
        name_low = Path(path).name.lower()
        is_de = any(k in name_low for k in (
            "wörterbuch", "woerterbuch", "neologikum",
            "deutsch", "de_", "_de.", "vollständige", "vollstandige",
        ))
        lang = "de" if is_de else "en"
        tagged = [{**e, "lang": lang} for e in new_entries]

        # Reload everything fresh from both MDs, then replace matching lang
        entries, paths, de_map, en_map, secondary_de, secondary_en = _load_lexicon()
        self._secondary_de = secondary_de      # für "auch:"-UI
        self._secondary_en = secondary_en
        # Remove any old entries of the same lang and add new ones
        entries = [e for e in entries if e.get("lang") != lang] + tagged
        if path not in paths:
            paths = [p for p in paths if Path(p).name.lower() != name_low] + [path]

        self._all_entries = entries
        self._md_paths    = paths
        self._engine      = SearchEngine(self._all_entries)
        self._analyzer    = SentenceAnalyzer(self._engine)
        self._update_status()
        self._show_welcome_detail()
        self._do_search()
        log.info("MD-Datei geladen (%s): %s  (%d Einträge)", lang.upper(), path, len(new_entries))

    # ─── Hilfsfunktionen ─────────────────────────────────────────────────────

    def _update_status(self, result_count: Optional[int] = None,
                       mode: str = "search", total_tokens: int = 0) -> None:
        total = len(self._engine.entries)
        # Header: Lexikon-Counter
        self._entry_count_var.set(f"▸ LEXICON: {total:,} ENTRIES".replace(",", "."))
        # Intel-Feed-Counter (links oben)
        if hasattr(self, "_intel_count_var"):
            if result_count is None:
                self._intel_count_var.set("")
            else:
                self._intel_count_var.set(f"{result_count} HITS")

        dir_label = ("GOA'ULD → DE/EN" if self._direction == "goa2de"
                     else "DE/EN → GOA'ULD")

        if mode == "sentence":
            if result_count == total_tokens:
                msg = (f"  {GLYPH_LOCKED}  ALL {total_tokens} TOKENS DECRYPTED  ·  "
                       f"{total} ENTRIES  ·  {dir_label}")
            else:
                msg = (f"  {GLYPH_CHEVRON}  {result_count}/{total_tokens} TOKENS DECRYPTED  ·  "
                       f"{total} ENTRIES  ·  {dir_label}")
        elif result_count is None:
            msg = (f"  {GLYPH_GATE}  STANDBY  ·  {total} ENTRIES LOADED  ·  "
                   f"DIR: {dir_label}")
        elif result_count == 0:
            msg = (f"  {GLYPH_KEK}  KEK!  —  NO INTERCEPTS  ·  "
                   f"DIR: {dir_label}")
        else:
            msg = (f"  {GLYPH_FOUND}  {result_count} INTERCEPTS  ·  "
                   f"TOTAL: {total} ENTRIES  ·  {dir_label}")
        self._status_var.set(msg)

    # ─── App starten ──────────────────────────────────────────────────────────

    def run(self) -> None:
        self.root.mainloop()


# ─────────────────────────────────────────────────────────────────────────────
# CLI MODUS  (Kompatibel mit dem Original-Script)
# ─────────────────────────────────────────────────────────────────────────────

def run_cli(args: argparse.Namespace) -> None:
    # In der --noconsole-EXE (PyInstaller) ist sys.stdout None. Dann wird das
    # Lexikon trotzdem geladen und das Ergebnis von --text ins Log geschrieben
    # (goauld_translator.log neben der EXE) – so lässt sich die gebaute EXE
    # automatisiert prüfen. Der interaktive Modus ist dort nicht bedienbar.
    headless = sys.stdout is None
    if not headless:
        print("\n" + "=" * 62)
        print(f"   JAFFA, KREE!  —  Goa'uld Linguistic Interface  v{__version__}")
        print("=" * 62)

    # Lade bevorzugt YAML (+ Overlay + Sprachpakete); explizites --md erzwingt den MD-Modus.
    hint = getattr(args, "md", None)
    if hint:
        all_entries, _found_paths = _load_mds(hint_en=hint)
    else:
        all_entries, _found_paths, _de_map, _en_map, _sec_de, _sec_en = _load_lexicon()
    if not all_entries:
        log.error("Kein Vokabular geladen. Abbruch.")
        sys.exit(2)

    engine = SearchEngine(all_entries)
    analyzer = SentenceAnalyzer(engine)
    lang_pref = getattr(args, "lang", "de")
    mode = getattr(args, "mode", "extended")
    dir_name = "Goa'uld -> Deutsch/Englisch" if args.dir == "goa2de" else "Deutsch/Englisch -> Goa'uld"

    if args.text:
        analysis = analyzer.analyze(args.text, args.dir, lang_pref=lang_pref)
        result = analyzer.build_translation(analysis, direction=args.dir, mode=mode)
        line = f"[{dir_name}]  {args.text}  ->  {result}"
        log.info("CLI: %s", line)
        if not headless:
            print(line)
        return

    if headless:
        log.error("Interaktiver CLI-Modus ist in der --noconsole-EXE nicht verfügbar (nutze --text).")
        return

    print(f"\nRichtung: {dir_name}")
    print("Eingabe: Text oder 'exit'\n")

    while True:
        try:
            user_input = input("> ").strip()
            if user_input.lower() in ("exit", "quit", "q"):
                print("Tek'ma'te!")
                break
            if not user_input:
                continue
            analysis = analyzer.analyze(user_input, args.dir, lang_pref=lang_pref)
            result = analyzer.build_translation(analysis, direction=args.dir, mode=mode)
            print(f"  ->  {result}\n")
        except (KeyboardInterrupt, EOFError):
            print("\nTek'ma'te!")
            break


# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description=f"Stargate: Goa'uld Linguistic Interface v{__version__}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Beispiele (GUI):
  python goauld_translator.py
  python goauld_translator.py --md /pfad/zum/dictionary.md

Beispiele (CLI):
  python goauld_translator.py --cli --dir goa2de
  python goauld_translator.py --cli --dir goa2de --text "Jaffa kree"
  python goauld_translator.py --cli --dir de2goa --text "Ich sterbe frei"

  Jaffa, kree!
        """,
    )
    parser.add_argument(
        "--md",
        type=str,
        default=None,
        help="Pfad zur Markdown-Wörterbuchdatei (optional, wird sonst automatisch gesucht)",
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="CLI-Modus statt GUI starten",
    )
    parser.add_argument(
        "--dir",
        choices=["goa2de", "de2goa"],
        default="goa2de",
        help="Übersetzungsrichtung (nur im CLI-Modus)",
    )
    parser.add_argument(
        "--text",
        type=str,
        default=None,
        help="Text direkt übersetzen (nur im CLI-Modus)",
    )
    parser.add_argument(
        "--lang",
        choices=["de", "en"],
        default="de",
        help="Quellsprache für DE/EN→Goa'uld im CLI-Modus",
    )
    parser.add_argument(
        "--mode",
        choices=["canonical", "extended", "literal", "goauld_style"],
        default="extended",
        help="Ausgabemodus für Übersetzungen (CLI)",
    )
    args = parser.parse_args()

    if args.cli:
        run_cli(args)
    else:
        if not TK_AVAILABLE:
            log.error("Tkinter ist nicht verfügbar. Bitte Python mit Tkinter-Unterstützung installieren.")
            log.error("Im CLI-Modus läuft das Script ohne Tkinter:  --cli")
            sys.exit(1)
        if not CTK_AVAILABLE:
            log.warning("CustomTkinter nicht gefunden — nutze Standard-Tkinter.")
            log.warning("Für das beste Erlebnis:  pip install customtkinter")
        else:
            log.info("CustomTkinter verfügbar — nutze CTK-GUI.")
        try:
            log.info("Initialisiere GoauldApp...")
            app = GoauldApp(md_path=args.md)
            log.info("Starte app.run()...")
            app.run()
            log.info("app.run() zurückgegeben.")
        except SystemExit:
            log.error("SystemExit während GUI-Start.")
            import traceback
            traceback.print_exc()
            input("FEHLER: SystemExit\nDrücke Enter zum Beenden...")
            sys.exit(1)
        except Exception as _gui_err:
            log.error("GUI-Fehler: %s", _gui_err, exc_info=True)
            import traceback
            _tb = traceback.format_exc()
            log.error(_tb)
            # Versuche, Fehler in einer MessageBox anzuzeigen
            try:
                import tkinter as tk
                from tkinter import messagebox as _mb
                _root = tk.Tk()
                _root.withdraw()
                _mb.showerror("GUI-Fehler", f"FEHLER: {_gui_err}\n\n{_tb}")
                _root.destroy()
            except Exception:
                pass
            input(f"\nFEHLER: {_gui_err}\n\n{_tb}\nDrücke Enter zum Beenden...")
            sys.exit(1)


if __name__ == "__main__":
    main()
