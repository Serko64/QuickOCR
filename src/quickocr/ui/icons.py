"""Icon-Beschaffung fuer Fenster und Tray/Menu Bar."""

from __future__ import annotations

import logging
import sys
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap

log = logging.getLogger(__name__)

#: Groessen, in denen jedes SVG gerastert wird - deckt Tray (16-32px) und
#: Fenster-/Taskleisten-Darstellung (48-256px) in einer QIcon ab.
_ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)


def assets_dir() -> Path:
    """Asset-Verzeichnis - im PyInstaller-Build liegt es unter ``sys._MEIPASS``."""
    bundled = getattr(sys, "_MEIPASS", None)
    if bundled:
        return Path(bundled) / "assets" / "icons"
    return Path(__file__).resolve().parents[3] / "assets" / "icons"


def _svg_icon(path: Path) -> QIcon | None:
    """SVG in eine QIcon rastern - ueber QSvgRenderer, nicht ueber QIcon(pfad).

    QIcon(str(svg_pfad)) haengt am Qt-Bildformat-Plugin fuer SVG. Das ist auf
    manchen Installationen (abhaengig von PATH/Plugin-Suchpfad) nicht auffindbar,
    obwohl das QtSvg-Modul selbst vorhanden ist - QIcon liefert dann still ein
    leeres Icon und Qt meldet nur "No Icon set", ohne dass die App abstuerzt.
    QSvgRenderer haengt nicht an diesem Plugin-Mechanismus und ist deshalb die
    zuverlaessigere Wahl.
    """
    try:
        from PySide6.QtSvg import QSvgRenderer
    except ImportError:
        log.warning("PySide6.QtSvg nicht verfuegbar - falle auf Ersatz-Icon zurueck")
        return None

    renderer = QSvgRenderer(str(path))
    if not renderer.isValid():
        log.warning("SVG nicht lesbar: %s", path)
        return None

    icon = QIcon()
    for size in _ICON_SIZES:
        image = QImage(QSize(size, size), QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(painter)
        painter.end()
        icon.addPixmap(QPixmap.fromImage(image))
    return icon


@lru_cache(maxsize=8)
def app_icon() -> QIcon:
    icon = _svg_icon(assets_dir() / "quickocr.svg")
    if icon is not None and not icon.isNull():
        return icon
    return QIcon(_fallback_pixmap(64, QColor("#1f6feb"), QColor("#ffffff")))


@lru_cache(maxsize=8)
def tray_icon() -> QIcon:
    """Icon fuer Tray bzw. Menu Bar.

    Auf macOS wird ein einfarbiges Template-Icon verwendet: das System faerbt es
    passend zur Menuleiste ein und dreht es im Dunkelmodus automatisch um.
    Unter Windows steht das Symbol auf wechselnden Hintergruenden, deshalb dort
    das farbige App-Icon.
    """
    if sys.platform == "darwin":
        icon = _svg_icon(assets_dir() / "tray-template.svg")
        if icon is not None and not icon.isNull():
            icon.setIsMask(True)
            return icon
    return app_icon()


def _fallback_pixmap(size: int, background: QColor, foreground: QColor) -> QPixmap:
    """Notnagel, falls die SVG-Dateien fehlen oder nicht renderbar sind - die
    App bekommt so in jedem Fall ein sichtbares Tray-Icon."""
    pixmap = QPixmap(QSize(size, size))
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(background)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(pixmap.rect().adjusted(2, 2, -2, -2), size * 0.22, size * 0.22)

    painter.setPen(QPen(foreground, max(2, size // 18)))
    top, bottom = int(size * 0.40), int(size * 0.58)
    painter.drawLine(int(size * 0.32), top, int(size * 0.68), top)
    painter.drawLine(int(size * 0.32), bottom, int(size * 0.56), bottom)
    painter.end()
    return pixmap
