# -*- mode: python ; coding: utf-8 -*-
# PyInstaller-Spec für die Windows-EXE.
#   pyinstaller goauld_translator.spec
# Die Assets (YAML-Lexikon, Sprachpakete, Markdown-Wörterbücher) werden als
# Ordner "assets" eingebettet; ein "assets"-Ordner neben der EXE hat Vorrang.

a = Analysis(
    ['goauld_translator.py'],
    pathex=['.'],
    binaries=[],
    datas=[('assets', 'assets')],
    hiddenimports=['yaml', 'goauld_engine'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='GoauldTranslator',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
