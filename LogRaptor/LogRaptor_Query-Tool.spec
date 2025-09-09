# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['LogRaptor_Query-Tool.py'],
    pathex=[],
    binaries=[],
    datas=[('lograptor.ico', '.'), ('LogRaptor_Splash_600.png', '.')],
    hiddenimports=['tkcalendar', 'PIL', 'PIL.Image', 'PIL.ImageTk'],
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
    name='LogRaptor_Query-Tool',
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
    icon=['lograptor.ico'],
)
