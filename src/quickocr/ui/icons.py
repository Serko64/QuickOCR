"""Icon acquisition for windows and tray/menu bar."""

from __future__ import annotations

import logging
import sys
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap

log = logging.getLogger(__name__)

#: Sizes each SVG is rasterized at - covers tray (16-32px) and window/taskbar
#: display (48-256px) in a single QIcon.
_ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)


def assets_root() -> Path:
    """Root of all bundled assets (icons, translations, ...).

    In a PyInstaller build this lives under ``sys._MEIPASS``.
    """
    bundled = getattr(sys, "_MEIPASS", None)
    if bundled:
        return Path(bundled) / "assets"
    return Path(__file__).resolve().parents[3] / "assets"


def assets_dir() -> Path:
    """Icon subdirectory - see `assets_root()`."""
    return assets_root() / "icons"


def _svg_icon(path: Path) -> QIcon | None:
    """Rasterize an SVG into a QIcon - via QSvgRenderer, not QIcon(path).

    QIcon(str(svg_path)) depends on Qt's SVG image format plugin. On some
    installations (depending on PATH/plugin search path) that plugin isn't
    found even though the QtSvg module itself is present - QIcon then
    silently returns an empty icon and Qt only logs "No Icon set" without the
    app crashing. QSvgRenderer doesn't depend on that plugin mechanism, so
    it's the more reliable choice.
    """
    try:
        from PySide6.QtSvg import QSvgRenderer
    except ImportError:
        log.warning("PySide6.QtSvg not available - falling back to placeholder icon")
        return None

    renderer = QSvgRenderer(str(path))
    if not renderer.isValid():
        log.warning("SVG not readable: %s", path)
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
    """Icon for the tray / menu bar.

    On macOS a monochrome template icon is used: the system tints it to
    match the menu bar and automatically inverts it in dark mode. On
    Windows the icon sits on varying backgrounds, so the colored app icon
    is used there instead.
    """
    if sys.platform == "darwin":
        icon = _svg_icon(assets_dir() / "tray-template.svg")
        if icon is not None and not icon.isNull():
            icon.setIsMask(True)
            return icon
    return app_icon()


def _fallback_pixmap(size: int, background: QColor, foreground: QColor) -> QPixmap:
    """Last resort if the SVG files are missing or unrenderable - this way
    the app always ends up with a visible tray icon."""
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
