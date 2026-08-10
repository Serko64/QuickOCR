"""Orchestration: wires up hotkey, capture, overlay, OCR, and clipboard.

The full flow of a capture:

    Hotkey  ->  check permission  ->  capture all monitors (freeze-frame)
            ->  overlay with the frozen image  ->  selection
            ->  compose the crop from the buffers
            ->  OCR on the worker thread  ->  text  ->  clipboard

Captured *before* the overlay: otherwise the overlay would end up
photographing itself.
"""

from __future__ import annotations

import logging

import cv2
import numpy as np
from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from quickocr import APP_NAME
from quickocr.core.clipboard import manager as clipboard
from quickocr.core.config.settings import Settings
from quickocr.core.geometry import Rect, ScreenInfo, VirtualDesktop
from quickocr.core.ocr import layout
from quickocr.core.ocr.engine import OcrResult, clear_model_cache
from quickocr.core.ocr.models import MODEL_TIERS, tr_tier_label
from quickocr.core.ocr.worker import OcrService
from quickocr.core.preprocessing.pipeline import PreprocessReport
from quickocr.platform import factory
from quickocr.platform.base import CapturedScreen, Hotkey, HotkeyError
from quickocr.ui import notify
from quickocr.ui.overlay.selector import SelectionOverlay
from quickocr.ui.settings.dialog import SettingsDialog
from quickocr.ui.tray import TrayMenu

log = logging.getLogger(__name__)


def screens_from_qt() -> list[ScreenInfo]:
    """Translate Qt screens into our platform-neutral description."""
    infos: list[ScreenInfo] = []
    for screen in QGuiApplication.screens():
        geometry = screen.geometry()
        dpr = float(screen.devicePixelRatio())
        infos.append(
            ScreenInfo(
                name=screen.name(),
                logical=Rect(geometry.x(), geometry.y(), geometry.width(), geometry.height()),
                dpr=dpr,
                # Provisional assumption; the capture layer replaces this
                # with the actual buffer size.
                physical_size=(
                    int(round(geometry.width() * dpr)),
                    int(round(geometry.height() * dpr)),
                ),
            )
        )
    return infos


def compose_selection(captures: list[CapturedScreen], selection: Rect) -> np.ndarray | None:
    """Compose an image from the monitor buffers for the given crop.

    For a selection on a single monitor, this is a plain crop. If the
    selection spans a monitor boundary, the parts are brought to the
    resolution of the sharpest involved monitor and composed - otherwise
    the Retina and non-Retina portions wouldn't line up.
    """
    if not captures:
        return None

    desktop = VirtualDesktop([c.screen for c in captures])
    parts = desktop.split(selection)
    if not parts:
        return None

    by_name = {c.screen.name: c.image for c in captures}

    if len(parts) == 1:
        part = parts[0]
        image = by_name.get(part.screen.name)
        if image is None:
            return None
        crop = image[
            part.source.y : part.source.bottom, part.source.x : part.source.right
        ]
        return np.ascontiguousarray(crop) if crop.size else None

    width, height = desktop.output_size(selection)
    if width <= 0 or height <= 0:
        return None

    canvas = np.zeros((height, width, 3), dtype=np.uint8)
    for part in parts:
        image = by_name.get(part.screen.name)
        if image is None:
            continue
        crop = image[part.source.y : part.source.bottom, part.source.x : part.source.right]
        if crop.size == 0:
            continue
        if (crop.shape[1], crop.shape[0]) != (part.dest.w, part.dest.h):
            crop = cv2.resize(
                crop, (part.dest.w, part.dest.h), interpolation=cv2.INTER_LANCZOS4
            )
        canvas[part.dest.y : part.dest.bottom, part.dest.x : part.dest.right] = crop

    return canvas


def looks_black(image: np.ndarray) -> bool:
    """Detects a completely black crop.

    That's the typical fingerprint of a missing screen recording permission
    (macOS) or a window protected against capture (Windows) - both cases
    where OCR would otherwise silently find nothing.
    """
    return image is not None and image.size > 0 and bool(image.max() <= 8)


class QuickOcrApp(QObject):
    def __init__(self, settings: Settings, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._captures: list[CapturedScreen] = []
        self._settings_dialog: SettingsDialog | None = None
        self._permission_warned = False

        self._capture_backend = factory.create_screen_capture()
        self._permissions = factory.create_permissions()
        self._autostart = factory.create_autostart()

        self._tray = TrayMenu(settings, self)
        self._notifier = notify.Notifier(self._tray.tray, settings.show_notifications)

        self._overlay = SelectionOverlay(self)
        self._overlay.selected.connect(self._on_selection)
        self._overlay.cancelled.connect(self._on_cancelled)

        self._ocr = OcrService(settings, self)
        self._ocr.finished.connect(self._on_ocr_finished)
        self._ocr.failed.connect(self._on_ocr_failed)
        self._ocr.progress.connect(self._tray.set_status)
        self._ocr.ready.connect(lambda: self._tray.set_status(self._ready_text()))

        self._hotkey_backend = factory.create_hotkey_backend()
        self._hotkey_backend.set_callback(self.start_capture)

        self._tray.capture_requested.connect(self.start_capture)
        self._tray.settings_requested.connect(self.open_settings)
        self._tray.quit_requested.connect(self.quit)
        self._tray.tier_selected.connect(self._on_tier_selected)
        self._tray.language_selected.connect(self._on_language_selected)
        self._tray.last_result_requested.connect(self._copy_last_again)

    # ---------------------------------------------------------------- Start

    def _ready_text(self) -> str:
        """Central spot for the "Bereit" tray status - avoids multiple,
        independent translation entries for the same text."""
        return self.tr("Bereit")

    def start(self) -> None:
        self._tray.show()
        self._apply_hotkey(self._settings.hotkey, announce=False)

        if self._settings.preload_model:
            # Only after the UI is up - otherwise the model load would delay
            # the tray icon appearing.
            QTimer.singleShot(400, self._ocr.preload)
        else:
            self._tray.set_status(self._ready_text())

        self._check_permissions_early()

        try:
            shortcut = Hotkey.parse(self._settings.hotkey).display
        except HotkeyError:
            shortcut = self._settings.hotkey
        self._notifier.info(
            self.tr("{0} laeuft").format(APP_NAME),
            self.tr("{0} druecken, um Text vom Bildschirm zu erfassen.").format(shortcut),
        )

    def _check_permissions_early(self) -> None:
        """Ask for screen recording permission as early as possible on macOS.

        If it's missing, the system silently returns an image without any
        windows - recognition then simply finds nothing, without an error.
        """
        if self._permissions.check_screen_capture():
            return
        self._permissions.request_screen_capture()
        QTimer.singleShot(1500, self._warn_missing_permission)

    def _warn_missing_permission(self) -> None:
        if self._permissions.check_screen_capture() or self._permission_warned:
            return
        self._permission_warned = True
        if notify.question(
            self.tr("Berechtigung fehlt"),
            self._permissions.explain("screen_capture"),
            self.tr("Systemeinstellungen oeffnen"),
            self.tr("Spaeter"),
        ):
            self._permissions.open_settings("screen_capture")

    # ------------------------------------------------------------------ Capture

    def start_capture(self) -> None:
        if self._overlay.active:
            log.debug("Selection already in progress")
            return
        if self._ocr.busy:
            self._notifier.warn(APP_NAME, self.tr("Eine Erkennung laeuft noch - kurz warten."))
            return

        if not self._permissions.check_screen_capture():
            self._permission_warned = False
            self._warn_missing_permission()
            return

        screens = screens_from_qt()
        if not screens:
            notify.error_dialog(
                self.tr("Kein Bildschirm"), self.tr("Es wurde kein Bildschirm gefunden.")
            )
            return

        try:
            self._captures = self._capture_backend.capture_all(screens)
        except Exception as exc:
            log.exception("Screen capture failed")
            notify.error_dialog(
                self.tr("Aufnahme fehlgeschlagen"),
                self.tr("Der Bildschirm konnte nicht aufgenommen werden."),
                str(exc),
            )
            return

        if not self._captures:
            notify.error_dialog(
                self.tr("Aufnahme fehlgeschlagen"),
                self.tr("Es konnte kein Bildschirminhalt aufgenommen werden."),
            )
            return

        self._tray.set_status(self.tr("Bereich auswaehlen ..."))
        self._overlay.show(self._captures)

    def _on_cancelled(self) -> None:
        self._captures = []
        self._tray.set_status(self._ready_text())

    def _on_selection(self, selection: Rect) -> None:
        image = compose_selection(self._captures, selection)
        self._captures = []

        if image is None or image.size == 0:
            self._tray.set_status(self._ready_text())
            self._notifier.warn(APP_NAME, self.tr("Der ausgewaehlte Bereich war leer."))
            return

        if looks_black(image):
            self._tray.set_status(self._ready_text())
            # macOS: almost always the missing screen recording permission.
            # Windows/Linux: no permission concept behind it, but rather a
            # single window that blocks capture (Windows) or a
            # Wayland/XWayland quirk (Linux) - "black_capture" covers both
            # and falls back to a generic message if no specific
            # explanation exists.
            kind = "screen_capture" if factory.IS_MACOS else "black_capture"
            notify.error_dialog(
                self.tr("Bereich nicht lesbar"),
                self.tr("Der aufgenommene Bereich ist vollstaendig schwarz."),
                self._permissions.explain(kind),
            )
            return

        log.info("Crop %dx%d px -> OCR", image.shape[1], image.shape[0])
        self._tray.set_status(self.tr("Text wird erkannt ..."))
        self._tray.set_busy(True)
        if not self._ocr.recognize(image):
            self._tray.set_busy(False)
            self._tray.set_status(self._ready_text())

    # ------------------------------------------------------------------ Result

    def _on_ocr_finished(self, result: OcrResult, report: PreprocessReport) -> None:
        self._tray.set_busy(False)
        self._tray.set_status(self._ready_text())

        if result.is_empty:
            self._notifier.warn(
                APP_NAME,
                self.tr(
                    "In diesem Bereich wurde kein Text gefunden. "
                    "Versuche einen groesseren Ausschnitt oder ein genaueres Modell."
                ),
            )
            return

        text = layout.normalize(layout.assemble(result.lines, self._settings.join_lines))
        self._tray.set_last_text(text)

        log.info(
            "OCR done: %d lines, %d characters, %d ms (preprocessing: %s)",
            len(result.lines),
            len(text),
            result.duration_ms,
            report.summary,
        )

        if not self._settings.auto_copy:
            self._notifier.info(
                APP_NAME,
                self.tr("{0} Zeichen erkannt - ueber das Menue kopierbar.").format(len(text)),
            )
            return

        if clipboard.copy_text(text):
            preview = text.strip().splitlines()[0][:60] if text.strip() else ""
            self._notifier.info(
                self.tr("Text kopiert  ({0} ms)").format(result.duration_ms),
                preview or self.tr("{0} Zeichen in der Zwischenablage.").format(len(text)),
            )

    def _on_ocr_failed(self, message: str) -> None:
        self._tray.set_busy(False)
        self._tray.set_status(self._ready_text())
        notify.error_dialog(self.tr("Texterkennung fehlgeschlagen"), message)

    def _copy_last_again(self) -> None:
        if self._tray.last_text and clipboard.copy_text(self._tray.last_text):
            self._notifier.info(APP_NAME, self.tr("Letztes Ergebnis erneut kopiert."))

    # -------------------------------------------------------------- Settings

    def open_settings(self) -> None:
        if self._settings_dialog is not None:
            self._settings_dialog.raise_()
            self._settings_dialog.activateWindow()
            return

        dialog = SettingsDialog(self._settings)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        dialog.settings_saved.connect(self.apply_settings)
        dialog.cache_cleared.connect(self._clear_cache)
        dialog.destroyed.connect(self._on_settings_closed)
        self._settings_dialog = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def _on_settings_closed(self) -> None:
        self._settings_dialog = None

    def apply_settings(self, settings: Settings) -> None:
        previous = self._settings
        self._settings = settings

        try:
            settings.save()
        except OSError as exc:
            log.exception("Could not save settings")
            notify.error_dialog(
                self.tr("Einstellungen nicht gespeichert"),
                self.tr(
                    "Die Einstellungen konnten nicht auf die Festplatte geschrieben "
                    "werden. Sie gelten bis zum Beenden von QuickOCR."
                ),
                str(exc),
            )

        if settings.hotkey != previous.hotkey:
            self._apply_hotkey(settings.hotkey, announce=True, fallback=previous.hotkey)

        if settings.launch_at_login != previous.launch_at_login:
            self._apply_autostart(settings.launch_at_login)

        self._notifier.set_enabled(settings.show_notifications)
        self._tray.update_settings(settings)
        self._ocr.update_settings(settings)

    def _on_tier_selected(self, tier: str) -> None:
        updated = self._settings.copy()
        updated.model_tier = tier
        self.apply_settings(updated)
        label = tr_tier_label(MODEL_TIERS[tier]) if tier in MODEL_TIERS else tier
        self._notifier.info(APP_NAME, self.tr("Modell: {0}").format(label))

    def _on_language_selected(self, language: str) -> None:
        updated = self._settings.copy()
        updated.language = language
        self.apply_settings(updated)

    def _apply_hotkey(self, text: str, announce: bool, fallback: str | None = None) -> None:
        try:
            hotkey = Hotkey.parse(text)
            self._hotkey_backend.register(hotkey)
        except HotkeyError as exc:
            log.warning("Hotkey %r could not be registered: %s", text, exc)
            # Deliberately no modal dialog: while start() runs, the Qt event
            # loop isn't going yet (app.exec() comes afterward), and a
            # QMessageBox.exec() here would halt the entire startup until
            # someone dismisses a dialog that's easy to miss - from the
            # outside that looks like a hung app with no tray icon. The tray
            # notification doesn't block and stays visible until the user
            # picks a different combination.
            self._notifier.warn(
                self.tr("Tastenkombination nicht verfuegbar"),
                self.tr("{0}: {1}").format(text, exc),
            )
            if fallback and fallback != text:
                self._settings.hotkey = fallback
                self._tray.update_settings(self._settings)
                self._apply_hotkey(fallback, announce=False)
            return

        if announce:
            self._notifier.info(
                APP_NAME, self.tr("Neue Tastenkombination: {0}").format(hotkey.display)
            )

    def _apply_autostart(self, enabled: bool) -> None:
        try:
            self._autostart.enable() if enabled else self._autostart.disable()
        except Exception as exc:
            log.exception("Could not change autostart")
            notify.error_dialog(
                self.tr("Autostart nicht aenderbar"),
                self.tr("Der Autostart-Eintrag konnte nicht angelegt bzw. entfernt werden."),
                str(exc),
            )

    def _clear_cache(self) -> None:
        if not notify.question(
            self.tr("Modell-Cache loeschen"),
            self.tr(
                "Alle heruntergeladenen OCR-Modelle werden entfernt. Beim naechsten "
                "Erfassen laedt QuickOCR sie erneut herunter - dafuer ist einmalig "
                "eine Internetverbindung noetig."
            ),
            self.tr("Loeschen"),
        ):
            return

        self._ocr.update_settings(self._settings)  # release the engine
        removed = clear_model_cache()
        self._notifier.info(APP_NAME, self.tr("{0} Dateien aus dem Cache entfernt.").format(removed))

    # ------------------------------------------------------------------ Shutdown

    def quit(self) -> None:
        log.info("QuickOCR is shutting down")
        try:
            self._hotkey_backend.unregister()
        except Exception:  # pragma: no cover
            log.exception("Hotkey not cleanly released")

        self._ocr.stop()

        close = getattr(self._capture_backend, "close", None)
        if callable(close):
            close()

        self._tray.hide()
        QApplication.quit()


def system_tray_available() -> bool:
    return QSystemTrayIcon.isSystemTrayAvailable()
