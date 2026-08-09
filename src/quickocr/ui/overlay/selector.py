"""Bereichsauswahl per Overlay.

Ablauf: Beim Hotkey wird zuerst der Bildschirm aufgenommen und *danach* das
Overlay geoeffnet, das dieses eingefrorene Bild abgedunkelt anzeigt. Dadurch

* landet das Overlay nie im Screenshot,
* steht das Bild waehrend der Auswahl still (keine Animationen, keine Cursor),
* wird nur einmal aufgenommen statt zweimal.

Pro Monitor gibt es ein eigenes randloses Fenster. Zieht der Nutzer ueber die
Monitorgrenze, behaelt Qt den Maus-Grab beim zuerst geklickten Fenster; die
Auswahl wird deshalb durchgehend in globalen (logischen) Koordinaten gefuehrt
und jedes Fenster rechnet sie sich selbst in seine lokale Sicht um.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, QPoint, QRect, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QGuiApplication,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QWidget

from quickocr.core.geometry import Rect
from quickocr.platform.base import CapturedScreen
from quickocr.ui.images import bgr_to_qpixmap

log = logging.getLogger(__name__)

DIM_COLOR = QColor(0, 0, 0, 110)
BORDER_COLOR = QColor(64, 158, 255)
HANDLE_COLOR = QColor(255, 255, 255)
LABEL_BG = QColor(20, 20, 22, 220)
HINT_BG = QColor(20, 20, 22, 200)

#: Kleiner als das ist mit hoher Wahrscheinlichkeit ein Fehlklick, kein Bereich.
MIN_SELECTION = 4


class _ScreenOverlay(QWidget):
    """Ein Vollbildfenster auf genau einem Monitor."""

    def __init__(self, captured: CapturedScreen, controller: "SelectionOverlay") -> None:
        super().__init__(None)
        self._controller = controller
        self._screen_info = captured.screen
        self._pixmap: QPixmap = bgr_to_qpixmap(captured.image, captured.screen.scale_x)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @property
    def origin(self) -> QPoint:
        """Linke obere Ecke dieses Monitors in globalen logischen Koordinaten."""
        return QPoint(self._screen_info.logical.x, self._screen_info.logical.y)

    def place(self) -> None:
        logical = self._screen_info.logical
        self.setGeometry(QRect(logical.x, logical.y, logical.w, logical.h))

    # ------------------------------------------------------------- Eingabe

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.RightButton:
            self._controller.cancel()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._controller.begin(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self._controller.update_point(event.globalPosition().toPoint())

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._controller.finish(event.globalPosition().toPoint())

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self._controller.cancel()
        else:
            super().keyPressEvent(event)

    # ------------------------------------------------------------ Zeichnen

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self._pixmap)

        selection = self._controller.selection_rect()
        local = None
        if selection is not None and not selection.isEmpty():
            local = selection.translated(-self.origin).intersected(self.rect())
            if local.isEmpty():
                local = None

        if local is None:
            painter.fillRect(self.rect(), DIM_COLOR)
            self._draw_hint(painter)
            return

        # Abdunkeln - aber nicht im ausgewaehlten Bereich, damit man dort das
        # Original in voller Helligkeit beurteilen kann.
        for band in (
            QRect(0, 0, self.width(), local.top()),
            QRect(0, local.bottom() + 1, self.width(), self.height() - local.bottom() - 1),
            QRect(0, local.top(), local.left(), local.height()),
            QRect(
                local.right() + 1,
                local.top(),
                self.width() - local.right() - 1,
                local.height(),
            ),
        ):
            if band.isValid() and not band.isEmpty():
                painter.fillRect(band, DIM_COLOR)

        painter.setPen(QPen(BORDER_COLOR, 1))
        painter.drawRect(local.adjusted(0, 0, -1, -1))
        self._draw_size_label(painter, local, selection)

    def _draw_size_label(self, painter: QPainter, local: QRect, selection: QRect) -> None:
        physical = self._screen_info.to_physical(
            Rect(selection.x(), selection.y(), selection.width(), selection.height())
        )
        text = f"{selection.width()} x {selection.height()}"
        if abs(self._screen_info.scale_x - 1.0) > 0.01:
            text += f"  ({physical.w} x {physical.h} px)"

        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)

        metrics = painter.fontMetrics()
        box = metrics.boundingRect(text).adjusted(-6, -4, 6, 4)

        # Label bevorzugt unter die Auswahl; am unteren Bildrand darueber.
        y = local.bottom() + 6
        if y + box.height() > self.height():
            y = max(0, local.top() - box.height() - 6)
        x = min(max(0, local.left()), max(0, self.width() - box.width()))
        box.moveTo(x, y)

        painter.fillRect(box, LABEL_BG)
        painter.setPen(HANDLE_COLOR)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

    def _draw_hint(self, painter: QPainter) -> None:
        if not self._controller.show_hint_on(self):
            return

        text = "Bereich aufziehen  ·  Esc oder Rechtsklick bricht ab"
        font = QFont()
        font.setPointSize(12)
        painter.setFont(font)

        metrics = painter.fontMetrics()
        box = metrics.boundingRect(text).adjusted(-16, -10, 16, 10)
        box.moveCenter(self.rect().center())
        box.moveTop(int(self.height() * 0.08))

        painter.fillRect(box, HINT_BG)
        painter.setPen(HANDLE_COLOR)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)


class SelectionOverlay(QObject):
    """Steuert alle Monitor-Overlays und liefert die getroffene Auswahl."""

    selected = Signal(object)  # core.geometry.Rect in globalen logischen Koordinaten
    cancelled = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._windows: list[_ScreenOverlay] = []
        self._start: QPoint | None = None
        self._current: QPoint | None = None
        self._active = False

    @property
    def active(self) -> bool:
        return self._active

    def show(self, captures: list[CapturedScreen]) -> None:
        if self._active:
            return
        if not captures:
            log.error("Keine Bildschirmaufnahme vorhanden - Overlay wird nicht geoeffnet")
            self.cancelled.emit()
            return

        self._active = True
        self._start = None
        self._current = None

        for captured in captures:
            window = _ScreenOverlay(captured, self)
            window.place()
            self._assign_screen(window, captured)
            window.show()
            window.raise_()
            self._windows.append(window)

        # Der Monitor unter dem Mauszeiger bekommt den Fokus - dort erwartet
        # der Nutzer die Tastatureingabe (Esc).
        focus_window = self._window_under_cursor() or (self._windows[0] if self._windows else None)
        if focus_window is not None:
            focus_window.activateWindow()
            focus_window.setFocus(Qt.FocusReason.OtherFocusReason)

    @staticmethod
    def _assign_screen(window: _ScreenOverlay, captured: CapturedScreen) -> None:
        """Fenster explizit dem richtigen QScreen zuordnen.

        Ohne das landet ein Fenster gelegentlich auf dem Hauptmonitor und
        bekaeme dessen devicePixelRatio - das Bild waere dann falsch skaliert.
        """
        handle = window.windowHandle()
        if handle is None:
            return
        for screen in QGuiApplication.screens():
            if screen.name() == captured.screen.name:
                handle.setScreen(screen)
                return

    def _window_under_cursor(self) -> _ScreenOverlay | None:
        if not self._windows:
            return None
        pos = QCursor.pos()
        for window in self._windows:
            if window.geometry().contains(pos):
                return window
        return None

    def show_hint_on(self, window: _ScreenOverlay) -> bool:
        """Hinweistext nur einmal zeigen - und zwar dort, wo die Maus steht."""
        if self._start is not None:
            return False
        target = self._window_under_cursor()
        return window is (target or (self._windows[0] if self._windows else None))

    # -------------------------------------------------------- Drag-Verlauf

    def begin(self, point: QPoint) -> None:
        self._start = point
        self._current = point
        self._repaint()

    def update_point(self, point: QPoint) -> None:
        if self._start is None:
            return
        self._current = point
        self._repaint()

    def finish(self, point: QPoint) -> None:
        if self._start is None:
            return
        self._current = point
        rect = self.selection_rect()
        self._teardown()

        if rect is None or rect.width() < MIN_SELECTION or rect.height() < MIN_SELECTION:
            log.info("Auswahl zu klein (%s) - abgebrochen", rect)
            self.cancelled.emit()
            return

        self.selected.emit(Rect(rect.x(), rect.y(), rect.width(), rect.height()))

    def cancel(self) -> None:
        if not self._active:
            return
        self._teardown()
        self.cancelled.emit()

    def selection_rect(self) -> QRect | None:
        if self._start is None or self._current is None:
            return None
        return QRect(self._start, self._current).normalized()

    def _repaint(self) -> None:
        for window in self._windows:
            window.update()

    def _teardown(self) -> None:
        self._active = False
        self._start = None
        self._current = None
        for window in self._windows:
            window.close()
        self._windows.clear()
