# Stargate — Goa'uld Translator ⬡

**English version: [README.md](README.md)**

Ein bidirektionaler Übersetzer für die Goa'uld-Sprache aus dem Stargate-Universum —
als **Windows-Desktop-App** (SGC-Terminal-GUI + CLI) und als **Android-App**.
Beide Apps teilen sich eine Übersetzungs-Engine und ein Vokabular (~10.000 Lexikoneinträge,
Kanon + Fanon, Deutsch und Englisch) und erscheinen gemeinsam unter einer Versionsnummer.

[![CI](https://github.com/DaWasteh/Goa-uld-Translator/actions/workflows/ci.yml/badge.svg)](https://github.com/DaWasteh/Goa-uld-Translator/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/DaWasteh/Goa-uld-Translator?label=release)](https://github.com/DaWasteh/Goa-uld-Translator/releases/latest)

## ⬇️ Downloads

Jedes Release enthält beide Plattformen — auf der
[**Releases-Seite**](https://github.com/DaWasteh/Goa-uld-Translator/releases/latest) einfach das Passende wählen:

| Plattform | Datei | Hinweise |
|:--|:--|:--|
| 🪟 **Windows** (x64) | `GoauldTranslator-<version>-windows-x64.exe` | Portabel, keine Installation, kein Python nötig |
| 🤖 **Android** | `GoauldTranslator-<version>-android.apk` | Android 8+, arm64-v8a / x86_64; „Unbekannte Quellen“ erlauben |

## 🗂 Aufbau des Repositories

```
Goauld Translator/
├── PC/               Windows-App  (customtkinter-GUI + CLI, PyInstaller)      → PC/README_DE.md
├── Android/          Android-App  (Flet / Flutter)                            → Android/README.md
├── shared/           ★ Single Source of Truth für BEIDE Apps
│   ├── goauld_engine/   Übersetzungs-Engine (Lexikon-Loader, Suche, Satzanalyse, Lemmatizer)
│   └── assets/          goauld_lexicon.yaml, goauld_overrides.yaml, goauld_expansion_v1…v7.yaml,
│                        goauld_root_registry.yaml, GOAULD_GRAMMAR.md, 4 Markdown-Wörterbücher
├── tools/            sync_shared.py · check_version.py · bump_version.py
├── docs/             LANGUAGE_GUIDE_DE.md / LANGUAGE_GUIDE_EN.md
├── .github/workflows CI (Lint + Tests) und Release (EXE + APK)
└── VERSION           die eine Versionsnummer für alles
```

`PC/goauld_engine`, `PC/assets`, `Android/goauld_engine` und `Android/assets` sind **Kopien**
von `shared/`. Sie existieren, damit jede App für sich gebaut werden kann (PyInstaller bzw. Flet
paketieren nur ihren eigenen Ordner). Die CI schlägt fehl, wenn eine Kopie von `shared/` abweicht.

## 🛠 Am Projekt arbeiten

**Vokabular oder Engine ändern** → in `shared/` bearbeiten, dann beide Apps synchronisieren:

```bash
python tools/sync_shared.py          # shared/ → PC/ und Android/ kopieren
python tools/sync_shared.py --check  # das prüft die CI
```

**Sprachpaket hinzufügen** → `shared/assets/goauld_expansion_v8.yaml` anlegen (gleiches Schema
wie v1–v7), synchronisieren, fertig — Pakete werden automatisch erkannt und in numerischer
Reihenfolge geladen.

**Apps und Tests ausführen**

```bash
# PC
cd PC && pip install customtkinter pyyaml pytest
python goauld_translator.py                                   # GUI
python goauld_translator.py --cli --dir de2goa --text "Jaffa"  # CLI
python -m pytest tests

# Android (Desktop-Vorschau + Engine-Tests)
cd Android && pip install -r requirements.txt
python main.py
python -m pytest tests
```

Details: [PC/README_DE.md](PC/README_DE.md) · [Android/README.md](Android/README.md) ·
[Android/BUILD_APK.md](Android/BUILD_APK.md) · Grammatik: [shared/assets/GOAULD_GRAMMAR.md](shared/assets/GOAULD_GRAMMAR.md) ·
Sprachführer: [docs/](docs/)

## 🚀 Release erstellen

Eine Version für beide Apps: Sie steht in `VERSION` und wird in `PC/goauld_translator.py`,
`Android/pyproject.toml` und der Engine gespiegelt.

```bash
python tools/bump_version.py 1.2.0   # setzt die Version überall
python tools/sync_shared.py
git commit -am "v1.2.0: …" && git push
git tag v1.2.0 && git push origin v1.2.0
```

Der Tag-Push startet `.github/workflows/release.yml`: Der Workflow prüft, dass Tag und
`VERSION` zusammenpassen, baut Windows-EXE und Android-APK und veröffentlicht ein GitHub-Release
mit Download-Tabelle für beide Plattformen und SHA-256-Prüfsummen.

## 📜 Historie

Bis v1.0.x lagen die beiden Apps in getrennten Repositories
([Goa-uld-Translator](https://github.com/DaWasteh/Goa-uld-Translator) für PC, `Goa-uld-Translator-Mobile`
für Android). Mit v1.1.0 wurden sie inklusive kompletter Historie in dieses Monorepo zusammengeführt.

## Lizenz

MIT — siehe [LICENSE](LICENSE). *Jaffa, kree!*
