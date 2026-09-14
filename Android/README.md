# Goa'uld Translator — Android 📱

Flet-basierte Android-App des Goa'uld-Übersetzers aus dem Stargate-Universum.
Teil des Monorepos [Goa-uld-Translator](../README.md); teilt sich Engine und
Vokabular mit der [PC-App](../PC/README.md).

## Download

Fertige APKs liegen bei den [GitHub-Releases](https://github.com/DaWasteh/Goa-uld-Translator/releases)
(`GoauldTranslator-<version>-android.apk`).

## Aufbau

```
Android/
├── app/               Flet-Oberfläche (main.py, theme.py)
├── goauld_engine/     Übersetzungs-Engine  ← Kopie von ../shared/goauld_engine (nicht direkt ändern)
├── assets/            YAML-Lexikon, Sprachpakete, Markdown-Wörterbücher ← Kopie von ../shared/assets
├── tests/             pytest-Suite der Engine (läuft ohne Flet-Fenster)
├── main.py            Flet-Entrypoint (APK)
├── pyproject.toml     Flet-Build-Konfiguration + Version
└── BUILD_APK.md       Ausführliche Build-Anleitung (lokal)
```

> **Engine oder Vokabular ändern?** Immer in `../shared/` bearbeiten und danach
> `python ../tools/sync_shared.py` ausführen – die CI lehnt Abweichungen ab.

## Entwicklung

```powershell
cd Android
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python main.py            # App am Desktop starten (Flet-Fenster)
python -m pytest tests    # Engine-Tests
```

## APK bauen

```powershell
flet build apk --verbose                    # universelle APK (arm64-v8a + x86_64)
flet build apk --arch arm64-v8a --verbose   # nur für Geräte
```

Die APK liegt danach unter `build/apk/`. Details, Signierung und Fehlerbehebung:
[BUILD_APK.md](BUILD_APK.md). Offizielle Releases baut die GitHub-Action
`.github/workflows/release.yml` beim Push eines Tags `vX.Y.Z`.
