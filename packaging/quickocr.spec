# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Windows, macOS, and Linux.

    pyinstaller packaging/quickocr.spec --noconfirm

Produces a `dist/QuickOCR/` directory on Windows and Linux (onedir - starts
noticeably faster than onefile since nothing needs to be extracted), plus
`dist/QuickOCR.app` on macOS.

The OCR models are **not** bundled: they download to the user cache on first
launch. That keeps the installer small and allows switching models at
runtime.
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).parent
IS_MACOS = sys.platform == "darwin"
IS_WINDOWS = sys.platform == "win32"

datas = [
    (str(ROOT / "assets" / "icons" / "quickocr.svg"), "assets/icons"),
    (str(ROOT / "assets" / "icons" / "tray-template.svg"), "assets/icons"),
]

# Compiled translation(s) - the .ts source isn't bundled, only the .qm that's
# loaded at runtime. If it's missing (e.g. because
# packaging/update_translations.py never ran), German as the source language
# still works fully - only "en" wouldn't be selectable.
_i18n_dir = ROOT / "assets" / "i18n"
if _i18n_dir.exists():
    for qm in _i18n_dir.glob("*.qm"):
        datas.append((str(qm), "assets/i18n"))

# The Linux .desktop integration needs a PNG instead of an SVG (not every
# icon theme loader rasterizes SVGs). Only bundled if `make_icons.py` has
# already run - build.sh calls it beforehand; a direct PyInstaller invocation
# without that still leaves QuickOCR itself fully working (the tray icon is
# rasterized at runtime).
_linux_png = ROOT / "assets" / "icons" / "png" / "quickocr-256.png"
if _linux_png.exists():
    datas.append((str(_linux_png), "assets/icons"))

# rapidocr reads its configuration and the model URLs at runtime from YAML
# files bundled in the package - without them the engine won't start.
#
# The ONNX files themselves are deliberately excluded: rapidocr stores
# downloaded models next to its own code by default. If the package had been
# used before, that would otherwise pack several hundred MB of models into
# the installer - exactly the ones QuickOCR loads into the user cache at
# runtime anyway.
datas += [
    (source, target)
    for source, target in collect_data_files("rapidocr", include_py_files=False)
    if Path(source).suffix.lower() not in {".onnx", ".pt", ".pth", ".pdmodel", ".pdiparams"}
]

hiddenimports = collect_submodules("rapidocr") + [
    "onnxruntime",
    "onnxruntime.capi._pybind_state",
]

excludes = [
    # Otherwise pulled in as a transitive dependency, adding dozens of MB
    # that a tray app never touches.
    "tkinter",
    "matplotlib",
    "pytest",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.Qt3DCore",
    "PySide6.QtCharts",
    "PySide6.QtDataVisualization",
    "PySide6.QtMultimedia",
    "PySide6.QtQuick",
    "PySide6.QtQml",
]

a = Analysis(
    [str(ROOT / "src" / "quickocr" / "__main__.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

pyz = PYZ(a.pure)

# ELF binaries (Linux) don't have an embedded icon resource like PE
# (Windows) or .app bundles (macOS) - there, the icon comes exclusively via
# the .desktop file (packaging/linux/quickocr.desktop).
if IS_MACOS:
    _exe_icon = str(ROOT / "assets" / "icons" / "quickocr.icns")
elif IS_WINDOWS:
    _exe_icon = str(ROOT / "assets" / "icons" / "quickocr.ico")
else:
    _exe_icon = None

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="QuickOCR",
    debug=False,
    strip=False,
    upx=False,
    # No console window: QuickOCR is a pure background application.
    console=False,
    icon=_exe_icon,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="QuickOCR",
)

if IS_MACOS:
    app = BUNDLE(
        coll,
        name="QuickOCR.app",
        icon=str(ROOT / "assets" / "icons" / "quickocr.icns"),
        bundle_identifier="com.quickocr.app",
        info_plist={
            "CFBundleName": "QuickOCR",
            "CFBundleDisplayName": "QuickOCR",
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleVersion": "1.0.0",
            "LSMinimumSystemVersion": "11.0",
            # Pure menu-bar app: no dock icon, no app switcher entry.
            "LSUIElement": True,
            "NSHighResolutionCapable": True,
            "NSHumanReadableCopyright": "Apache-2.0",
        },
    )
