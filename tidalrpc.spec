# -*- mode: python ; coding: utf-8 -*-

import os


a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("QTdesign.ui", "."),
        ("settings.ini", "."),
        ("tidal_icon.png", "."),
    ],
    hiddenimports=[
        "comtypes.stream",
        "pywinauto.controls.uiawrapper",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Optional dependencies that are not used at runtime.
        "numpy",
        "PIL",
        # Qt modules the application never imports.
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
        "PySide6.QtQuick",
        "PySide6.QtQuickWidgets",
        "PySide6.QtQml",
        "PySide6.QtSvg",
        "PySide6.QtSvgWidgets",
        "PySide6.QtVirtualKeyboard",
    ],
    noarchive=False,
    optimize=0,
)

# Qt ships a software OpenGL fallback and extra modules/plugins that this
# widget-only application does not use. Drop them to keep the executable small.
_EXCLUDED_BINARIES = {
    "opengl32sw.dll",
    "qt6quick.dll",
    "qt6pdf.dll",
    "qt6qml.dll",
    "qt6qmlmodels.dll",
    "qt6qmlmeta.dll",
    "qt6qmlworkerscript.dll",
    "qt6svg.dll",
    "qt6virtualkeyboard.dll",
    "qpdf.dll",
    "qsvg.dll",
    "qsvgicon.dll",
    "qtvirtualkeyboardplugin.dll",
}
a.binaries = [
    entry
    for entry in a.binaries
    if os.path.basename(entry[0]).lower() not in _EXCLUDED_BINARIES
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="TIDAL RPC",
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
    icon=["tidal_icon.ico"],
    version="version_info.txt",
)
