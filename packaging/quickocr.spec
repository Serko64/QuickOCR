# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller-Spezifikation fuer Windows, macOS und Linux.

    pyinstaller packaging/quickocr.spec --noconfirm

Erzeugt unter Windows und Linux ein `dist/QuickOCR/`-Verzeichnis (onedir -
startet deutlich schneller als onefile, weil nichts entpackt werden muss) und
unter macOS zusaetzlich `dist/QuickOCR.app`.

Die OCR-Modelle werden **nicht** mitgeliefert: sie laden beim ersten Start in
den Benutzer-Cache. Das haelt den Installer klein und macht den Modellwechsel
zur Laufzeit moeglich.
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

# Fuer die .desktop-Integration unter Linux braucht es ein PNG statt eines
# SVG (nicht jeder Icon-Theme-Loader rastert SVGs zuverlaessig). Nur
# mitnehmen, wenn `make_icons.py` bereits gelaufen ist - build.sh ruft es
# vorher auf, ein direkter PyInstaller-Aufruf ohne das laesst QuickOCR selbst
# unveraendert lauffaehig (das Tray-Icon wird zur Laufzeit gerastert).
_linux_png = ROOT / "assets" / "icons" / "png" / "quickocr-256.png"
if _linux_png.exists():
    datas.append((str(_linux_png), "assets/icons"))

# rapidocr liest seine Konfiguration und die Modell-URLs zur Laufzeit aus
# YAML-Dateien im Paket - ohne die startet die Engine nicht.
#
# Die ONNX-Dateien werden dabei ausdruecklich ausgeschlossen: rapidocr legt
# heruntergeladene Modelle standardmaessig neben seinem eigenen Code ab. Wer das
# Paket vorher einmal benutzt hat, wuerde sonst mehrere hundert MB Modelle in
# den Installer packen - und zwar genau die, die QuickOCR zur Laufzeit ohnehin
# in den Benutzer-Cache laedt.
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
    # Zieht sonst als transitive Abhaengigkeit dutzende MB mit, die eine
    # Tray-Anwendung nie anfasst.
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

# ELF-Binaries (Linux) kennen kein eingebettetes Icon-Resource wie PE (Windows)
# oder .app-Bundles (macOS) - dort kommt das Icon ausschliesslich ueber die
# .desktop-Datei (packaging/linux/quickocr.desktop).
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
    # Kein Konsolenfenster: QuickOCR ist eine reine Hintergrundanwendung.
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
            # Reine Menu-Bar-Anwendung: kein Dock-Symbol, kein App-Umschalter.
            "LSUIElement": True,
            "NSHighResolutionCapable": True,
            "NSHumanReadableCopyright": "Apache-2.0",
        },
    )
