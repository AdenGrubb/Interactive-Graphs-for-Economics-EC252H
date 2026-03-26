# -*- mode: python ; coding: utf-8 -*-
import sys

a = Analysis(
    ['islm_adas.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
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
    name='ISLM_ADAS_Model',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=sys.platform == 'win32',   # UPX compression on macOS can break ARM builds
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

# On macOS, wrap the executable in a proper .app bundle
if sys.platform == 'darwin':
    app = BUNDLE(
        exe,
        name='ISLM_ADAS_Model.app',
        icon=None,
        bundle_identifier='com.islmadas.model',
    )
