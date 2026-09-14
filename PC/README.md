# Stargate — Goa'uld Linguistic Interface ⬡
### Version 1.1.0

A bidirectional translator for the Goa'uld language from the Stargate franchise. This tool offers both an immersive graphical user interface (GUI) styled as an SGC command terminal and a Command-Line Interface (CLI).

The interface combines a structured YAML lexicon, four extensible Markdown dictionary files, and an embedded core vocabulary to analyze individual words and entire sentences.

---

## 🆕 What's new in v1.1.0 — Monorepo release

- **One repository, one version for PC and Android.** The PC app now lives in `PC/`, the Android app in `Android/`; both share the translation engine and vocabulary from `shared/` (see the [root README](../README.md)).
- **Shared engine `goauld_engine`.** The ~1,450 lines of engine code that used to be embedded in `goauld_translator.py` were replaced by the modular engine package that the Android app already used. The PC app got every improvement made there: sentence-level language detection, a much larger German/English lemmatizer (irregular verbs, prefix verbs, pronoun folding), punctuation-tolerant phrase matching and source-priority deduplication.
- **Seven language packs.** `assets/goauld_expansion_v1.yaml` … `v7.yaml` (about 730 additional terms, e.g. *Welt → Ta'djer*, *Problem → Kesen*) are loaded automatically on top of the base lexicon and the overrides — **~10,000 flat entries** instead of ~10,000. New packs only need to be dropped into `assets/`.
- **All data in `assets/`.** YAML lexicon, overrides, root registry, grammar and the four Markdown dictionaries moved from the repo root into `assets/`; the EXE embeds this folder and an `assets/` folder next to the EXE takes precedence.
- **Language choice is respected.** With 🇬🇧 EN selected, ambiguous sentences such as *I can see* are no longer read as German (*See* = lake).
- **GUI fixes for customtkinter 6:** switching to the BRIEFING/DEBRIEF tab crashed (tab names had drifted apart) and the scanline overlay covered the whole window (canvas is now placed behind all widgets).
- **Simpler EXE build:** `pyinstaller goauld_translator.spec`. Official builds are published by GitHub Actions for every `vX.Y.Z` tag together with the Android APK.

---

## ✨ Features

- **Bidirectional Translation** — Translates fluently from Goa'uld to English/German and vice versa. Direction and language can be toggled at any time.

- **Intelligent Sentence Analysis** — Analyzes entire sentences token by token, showing primary meanings, alternatives, polysemous `auch:` variants, and linguistic tips in the `⊕ DEBRIEF` tab.

- **Live Transmission** — A real-time translation view (`⚡ LIVE-TRANSMISSION`) reads from the main search bar with debounced updates — no dialog popups required.

- **Briefing View** — The `◈ BRIEFING` tab displays structured meaning parts, grammar tips, semantic relatives, and source-cited alternatives for any selected entry.

- **Fuzzy-Search Engine** — Finds entries through exact matching, prefix matching, and fuzzy matching — even typos lead to the right term. Includes language-preference scoring, source prioritization, and dynamic fuzzy thresholds for short words.

- **SGC Command Terminal GUI** — Immersive interface based on `customtkinter` with a *Dark / Gold / Blue / Orange* palette, classification bar, pulsing chevron indicators, event-horizon glyphs, and resizable panels via a gate-blue sash divider. A fallback to standard `tkinter` is integrated.

- **Terminal / CLI Mode** — For quick translations directly in your console using the `--cli` flag.

- **YAML Lexicon with Tier System** — Canonical sources (`canon_series`, `canon_film`) outrank fanon extensions, so polysemous terms get a canonically grounded primary choice while every additional variant is surfaced as `secondary`.

- **Markdown Auto-Parsing as fallback** — Automatically reads vocabulary from tables within Markdown files. Supports both direct `Goa'uld → English/German` tables and reversed `Deutsch → Goa'uld: Direktzuordnung` sections, including variants with suffixes (`(Neologikum)`, `(Fictionary)`, etc.).

- **Auto-Installer** — Automatically attempts to install `customtkinter` in the background if it is missing, with `ensurepip` fallback guidance.

- **DE_MAP Priority** — For German→Goa'uld translation (`de2goa`), the direct German dictionary (DE_MAP) always takes priority over the fuzzy engine, ensuring accurate phrase-based translations.

- **Multi-Word Phrase Engine Search** — The engine now also searches for multi-word phrases, not just DE_MAP, improving coverage for complex German expressions.

- **Source Prioritization** — The engine deduplicates entries by source: main dictionaries (priority 3) outrank Fictionary/Neologikum (priority 2) outrank gap-fill (priority 0). Secondary sources also receive a −15 score penalty.

- **Optimized Scoring** — Direction-aware bonuses: German→Goa'uld searches receive priority for exact/prefix matches. Short words (≤6 chars) get a higher fuzzy threshold to prevent random matches.

- **Enhanced Stemming** — German lemma detection with verb conjugation (1st/2nd/3rd person singular → infinitive), noun plurals, genitive → nominative, superlative/comparative → positive, contractions (`im → in dem`, `zum → zu dem`, `ans → an das`, `beim → bei dem`), umlaut variants (ä↔a, ö↔o, ü↔u, ß↔ss), and compound bridges (`-heit`, `-keit`, `-ung`, `-lich`, `-isch`).

---

## 🚀 Installation

Make sure you have **Python 3** installed on your system.

Clone the repository and install the required libraries:

```bash
git clone https://github.com/DaWasteh/Goa-uld-Translator.git
cd Goa-uld-Translator/PC
pip install customtkinter pyyaml
```

> **Ready-made Windows EXE:** see the [Releases page](https://github.com/DaWasteh/Goa-uld-Translator/releases) — no Python required.

> **Note:** The script will attempt an automatic background installation if it detects that `customtkinter` is missing. If `pyyaml` is missing, the tool falls back to the Markdown loader automatically, with a corresponding warning in the log.

---

## 💻 Usage

### GUI Mode (Graphical Interface)

Simply start the application without any parameters to open the GUI:

```bash
python goauld_translator.py
```

To load a specific Markdown dictionary file directly (forces MD mode, skipping YAML):

```bash
python goauld_translator.py --md path/to/file.md
```

### CLI Mode (Command Line)

Use the `--cli` flag for efficient terminal use. Translate a string directly or enter interactive mode:

```bash
# Interactive Mode (Goa'uld to English/German)
python goauld_translator.py --cli --dir goa2de

# Direct translation of a specific sentence
python goauld_translator.py --cli --dir goa2de --text "Jaffa kree"
```

---

## 📦 Pack as .EXE (Windows)

Distribute the script as a standalone Windows application using `pyinstaller`:

```powershell
pip install pyinstaller pyyaml customtkinter
pyinstaller goauld_translator.spec
```

The finished `dist/GoauldTranslator.exe` embeds the whole `assets/` folder (YAML lexicon, language packs, Markdown dictionaries) and the shared engine.

> **Swappable vocabulary:** an `assets/` folder placed next to the EXE takes precedence over the embedded one — drop in an updated YAML or a new `goauld_expansion_v8.yaml` without rebuilding.

> **If you hit a `PermissionError` during the build:** make sure no old `GoauldTranslator.exe` is still running and that no Explorer window has the `dist` folder open. `Remove-Item -Recurse -Force .\build, .\dist` clears leftovers.

---

## 📚 Vocabulary & Data

This project ships with a structured YAML lexicon alongside four Markdown dictionary files. On startup, `assets/goauld_lexicon.yaml` is loaded preferentially (**~10,000 entries** with priority tiers and bilingual glosses); if the YAML is missing, the fallback loader parses all four Markdown files into a unified lexicon (**~3,463 entries, 3,244 after deduplication**).

### Official Dictionaries

These two dictionaries document the canonical vocabulary attested across the Stargate film, ten seasons of SG-1, *The Ultimate Visual Guide*, the SG-1 Roleplaying Game, the *Unleashed* mobile game, and fan community analyses. Each contains approximately **230 documented entries** plus around **272 German→Goa'uld direct mappings**.

| File | Language | Description |
|------|----------|-------------|
| `assets/Goauld-Dictionary.md` | English | Complete canonical Goa'uld vocabulary with etymologies, grammar notes, and episode sources |
| `assets/Goauld-Woerterbuch.md` | German | German-language counterpart of the canonical dictionary |

> **Created by:** Claude Opus 4.6 Extended Research

---

### Fictional Dictionaries (Constructed Extensions)

These two dictionaries systematically extend the canonical vocabulary into areas the show left undocumented — body parts, numbers, emotions, colors, technology, and abstract reasoning — using only attested canonical roots and documented morphological rules (Swadesh framework, compound logic, vowel shifting, Unas inheritance). Each contains approximately **1,000–1,500 entries** plus **800+ direct mappings**.

| File | Language | Description |
|------|----------|-------------|
| `assets/Goauld-Fictionary.md` | English | Swadesh foundation, semantic extensions, and modern concepts |
| `assets/Goauld-Neologikum.md` | German | German-language neologisms for modern and abstract vocabulary |

> **Created by:** Collaborative effort between **Google Gemini 3.1 Pro Deep Research** and **Claude Opus 4.6 Extended Research**

---

### Consolidated YAML Lexicon

`goauld_lexicon.yaml` is the merged distillation of all four Markdown dictionaries with additional per-sense metadata:

- **Tier system** (`canon_series`, `canon_film`, `canon_guide`, `canon_rpg`, `abydonian`, `fanon_strict`, `fanon_derived`, …) as an authority signal
- **Priorities** for tiebreakers among polysemous terms (canonical choice wins primary)
- **`glosses.de` / `glosses.en`** per sense for clean bilingual lookup
- **~163 DE and ~132 EN secondary entries** powering the new `auch:` display

---

## 🤝 Contributing

> **Note:** engine (`goauld_engine/`) and vocabulary (`assets/`) are copies of `../shared/`. Edit them there and run `python ../tools/sync_shared.py` — CI rejects diverging copies.

**Kree!** Want to expand the dictionary or improve the code? Pull requests are always welcome.

- Add new vocabulary as a new table row in any Markdown file — the parser handles the rest.
- For reverse mappings (German → Goa'uld), use a section with title `Deutsch → Goa'uld: Direktzuordnung` (or variants with suffixes).
- Entries can carry language tags (`lang: "de"` / `lang: "en"`) for improved search scoring.
- The fictional dictionaries follow strict canonical morphological rules — please maintain consistency with attested roots.
- For structured YAML contributions: add new entries to `goauld_lexicon.yaml` with appropriate `tier` and `priority`; `goauld_engine/yaml_loader.py` handles expansion.

**Tek'ma'te.**