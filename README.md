# Stargate — Goa'uld Translator ⬡

**Deutsche Version: [README_DE.md](README_DE.md)**

A bidirectional translator for the Goa'uld language from the Stargate franchise —
available as a **Windows desktop app** (SGC-terminal GUI + CLI) and as an **Android app**.
Both apps share one translation engine and one vocabulary (~10,000 lexicon entries,
canon + fanon, German and English) and are released together under a single version.

[![CI](https://github.com/DaWasteh/Goa-uld-Translator/actions/workflows/ci.yml/badge.svg)](https://github.com/DaWasteh/Goa-uld-Translator/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/DaWasteh/Goa-uld-Translator?label=release)](https://github.com/DaWasteh/Goa-uld-Translator/releases/latest)

## ⬇️ Downloads

Every release ships both platforms — pick what you need on the
[**Releases page**](https://github.com/DaWasteh/Goa-uld-Translator/releases/latest):

| Platform | File | Notes |
|:--|:--|:--|
| 🪟 **Windows** (x64) | `GoauldTranslator-<version>-windows-x64.exe` | Portable, no installation, no Python needed |
| 🤖 **Android** | `GoauldTranslator-<version>-android.apk` | Android 8+, arm64-v8a / x86_64; allow "unknown sources" |

## 🗂 Repository layout

```
Goauld Translator/
├── PC/               Windows app  (customtkinter GUI + CLI, PyInstaller)      → PC/README.md
├── Android/          Android app  (Flet / Flutter)                            → Android/README.md
├── shared/           ★ Single source of truth for BOTH apps
│   ├── goauld_engine/   translation engine (lexicon loader, search, analyzer, lemmatizer)
│   └── assets/          goauld_lexicon.yaml, goauld_overrides.yaml, goauld_expansion_v1…v7.yaml,
│                        goauld_root_registry.yaml, GOAULD_GRAMMAR.md, 4 Markdown dictionaries
├── tools/            sync_shared.py · check_version.py · bump_version.py
├── docs/             LANGUAGE_GUIDE_DE.md / LANGUAGE_GUIDE_EN.md
├── .github/workflows CI (lint + tests) and Release (EXE + APK)
└── VERSION           the one version number for everything
```

`PC/goauld_engine`, `PC/assets`, `Android/goauld_engine` and `Android/assets` are **copies**
of `shared/`. They exist so that each app can be built on its own (PyInstaller / Flet package
only their own folder). CI fails if a copy diverges from `shared/`.

## 🛠 Working on the project

**Change vocabulary or engine logic** → edit in `shared/`, then sync both apps:

```bash
python tools/sync_shared.py          # copy shared/ → PC/ and Android/
python tools/sync_shared.py --check  # what CI runs
```

**Add a language pack** → drop `shared/assets/goauld_expansion_v8.yaml` (same schema as v1–v7),
sync, done — packs are discovered automatically and loaded in numeric order.

**Run the apps and tests**

```bash
# PC
cd PC && pip install customtkinter pyyaml pytest
python goauld_translator.py                                   # GUI
python goauld_translator.py --cli --dir de2goa --text "Jaffa"  # CLI
python -m pytest tests

# Android (desktop preview + engine tests)
cd Android && pip install -r requirements.txt
python main.py
python -m pytest tests
```

Details: [PC/README.md](PC/README.md) · [Android/README.md](Android/README.md) ·
[Android/BUILD_APK.md](Android/BUILD_APK.md) · grammar: [shared/assets/GOAULD_GRAMMAR.md](shared/assets/GOAULD_GRAMMAR.md) ·
language guides: [docs/](docs/)

## 🚀 Releasing

One version for both apps, stored in `VERSION` and mirrored into `PC/goauld_translator.py`,
`Android/pyproject.toml` and the engine.

```bash
python tools/bump_version.py 1.2.0   # sets the version everywhere
python tools/sync_shared.py
git commit -am "v1.2.0: …" && git push
git tag v1.2.0 && git push origin v1.2.0
```

Pushing the tag triggers `.github/workflows/release.yml`: it verifies the tag matches
`VERSION`, builds the Windows EXE and the Android APK, and publishes a GitHub release with a
download table for both platforms plus SHA-256 checksums.

## 📜 History

Until v1.0.x the two apps lived in separate repositories
([Goa-uld-Translator](https://github.com/DaWasteh/Goa-uld-Translator) for PC, `Goa-uld-Translator-Mobile`
for Android). v1.1.0 merged them into this monorepo with full history of both.

## License

MIT — see [LICENSE](LICENSE). *Jaffa, kree!*
