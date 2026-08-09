"""Erzeugt aus den SVG-Quellen die plattformspezifischen Icon-Formate.

    python packaging/make_icons.py

Rasterisiert wird mit Qt (ist ohnehin eine Abhaengigkeit), geschrieben mit
Pillow. Das ``.icns`` fuer macOS baut ``iconutil`` aus dem erzeugten
``.iconset``-Ordner - dieses Werkzeug gibt es nur auf dem Mac, deshalb wird
dieser Schritt auf anderen Systemen uebersprungen.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "icons"
SOURCE = ASSETS / "quickocr.svg"

ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]
ICNS_SIZES = [16, 32, 64, 128, 256, 512, 1024]


def rasterize(svg: Path, size: int, target: Path) -> None:
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    if QGuiApplication.instance() is None:
        QGuiApplication(sys.argv)

    image = QImage(QSize(size, size), QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)

    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(str(svg)).render(painter)
    painter.end()

    target.parent.mkdir(parents=True, exist_ok=True)
    if not image.save(str(target), "PNG"):
        raise RuntimeError(f"Konnte {target} nicht schreiben")


def build_png_set() -> dict[int, Path]:
    out = ASSETS / "png"
    sizes = sorted(set(ICO_SIZES + ICNS_SIZES))
    result = {}
    for size in sizes:
        target = out / f"quickocr-{size}.png"
        rasterize(SOURCE, size, target)
        result[size] = target
    print(f"{len(result)} PNG-Groessen -> {out}")
    return result


def build_ico(pngs: dict[int, Path]) -> None:
    from PIL import Image

    target = ASSETS / "quickocr.ico"
    base = Image.open(pngs[256]).convert("RGBA")
    base.save(target, format="ICO", sizes=[(s, s) for s in ICO_SIZES])
    print(f"Windows-Icon -> {target}")


def build_icns(pngs: dict[int, Path]) -> None:
    iconset = ASSETS / "quickocr.iconset"
    iconset.mkdir(parents=True, exist_ok=True)

    # Namensschema von iconutil: je Groesse eine normale und eine @2x-Variante.
    for size in [16, 32, 128, 256, 512]:
        (iconset / f"icon_{size}x{size}.png").write_bytes(pngs[size].read_bytes())
        double = size * 2
        if double in pngs:
            (iconset / f"icon_{size}x{size}@2x.png").write_bytes(pngs[double].read_bytes())

    if sys.platform != "darwin":
        print(f"Iconset -> {iconset} (.icns braucht iconutil auf macOS)")
        return

    target = ASSETS / "quickocr.icns"
    subprocess.run(
        ["iconutil", "-c", "icns", str(iconset), "-o", str(target)], check=True
    )
    print(f"macOS-Icon -> {target}")


def main() -> int:
    if not SOURCE.exists():
        print(f"Quelle fehlt: {SOURCE}", file=sys.stderr)
        return 1
    pngs = build_png_set()
    build_ico(pngs)
    build_icns(pngs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
