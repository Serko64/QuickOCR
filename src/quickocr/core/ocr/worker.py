"""OCR in einem eigenen Thread.

Die Engine wird ausschliesslich in diesem Thread angefasst - dadurch bleibt die
ONNX-Session an einen Thread gebunden (was onnxruntime deutlich lieber ist) und
die UI friert waehrend der Inferenz nicht ein.

Kommunikation laeuft ueber Qt-Signale; `QueuedConnection` sorgt dafuer, dass die
eigentliche Arbeit im Worker-Thread stattfindet und die Ergebnisse im UI-Thread
ankommen.
"""

from __future__ import annotations

import logging

import numpy as np
from PySide6.QtCore import QObject, QThread, Qt, Signal, Slot

from quickocr.core.config.settings import Settings
from quickocr.core.ocr.engine import OcrEngine, OcrError, OcrResult
from quickocr.core.preprocessing.pipeline import PreprocessReport, preprocess

log = logging.getLogger(__name__)


class _Worker(QObject):
    """Lebt im Worker-Thread. Nie direkt von aussen aufrufen - nur per Signal."""

    finished = Signal(object, object)  # OcrResult, PreprocessReport
    failed = Signal(str)
    progress = Signal(str)
    ready = Signal()

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._engine = OcrEngine(settings)
        self._settings = settings

    @Slot()
    def preload(self) -> None:
        try:
            self._engine.load(progress=self.progress.emit)
            self.ready.emit()
        except OcrError as exc:
            log.exception("Vorladen fehlgeschlagen")
            self.failed.emit(str(exc))

    @Slot(object)
    def recognize(self, image: np.ndarray) -> None:
        try:
            if not self._engine.is_loaded:
                self.progress.emit("OCR-Modell wird geladen ...")
            prepared, report = preprocess(image, self._settings.preprocessing_mode)
            result = self._engine.run(prepared)
            self.finished.emit(result, report)
        except OcrError as exc:
            log.exception("OCR fehlgeschlagen")
            self.failed.emit(str(exc))
        except Exception as exc:  # defensiv: ein Absturz hier wuerde die App killen
            log.exception("Unerwarteter Fehler bei der OCR")
            self.failed.emit(f"Unerwarteter Fehler bei der Texterkennung: {exc}")

    @Slot(object)
    def update_settings(self, settings: Settings) -> None:
        self._settings = settings
        if self._engine.apply_settings(settings):
            log.info("Modellwechsel -> Engine wird neu geladen")
            if settings.preload_model:
                self.preload()

    @Slot()
    def shutdown(self) -> None:
        self._engine.unload()


class OcrService(QObject):
    """Thread-Fassade fuer den Rest der Anwendung.

    Aussen sichtbar sind nur `recognize()` und die Signale - wo die Arbeit
    passiert, muss die UI nicht wissen.
    """

    finished = Signal(object, object)
    failed = Signal(str)
    progress = Signal(str)
    ready = Signal()

    _request_preload = Signal()
    _request_recognize = Signal(object)
    _request_settings = Signal(object)
    _request_shutdown = Signal()

    def __init__(self, settings: Settings, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._busy = False

        self._thread = QThread()
        self._thread.setObjectName("quickocr-ocr")
        self._worker = _Worker(settings)
        self._worker.moveToThread(self._thread)

        self._request_preload.connect(self._worker.preload, Qt.ConnectionType.QueuedConnection)
        self._request_recognize.connect(self._worker.recognize, Qt.ConnectionType.QueuedConnection)
        self._request_settings.connect(
            self._worker.update_settings, Qt.ConnectionType.QueuedConnection
        )
        self._request_shutdown.connect(self._worker.shutdown, Qt.ConnectionType.QueuedConnection)

        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.progress.connect(self.progress)
        self._worker.ready.connect(self.ready)

        self._thread.start()

    @property
    def busy(self) -> bool:
        return self._busy

    def preload(self) -> None:
        self._request_preload.emit()

    def recognize(self, image: np.ndarray) -> bool:
        """Erkennung anstossen. False, wenn bereits eine laeuft.

        Bewusst keine Warteschlange: zwei parallele Aufnahmen wuerden am Ende um
        die Zwischenablage konkurrieren, und das Ergebnis waere Zufall.
        """
        if self._busy:
            log.info("OCR laeuft bereits - Anfrage verworfen")
            return False
        self._busy = True
        self._request_recognize.emit(image)
        return True

    def update_settings(self, settings: Settings) -> None:
        self._request_settings.emit(settings)

    def stop(self) -> None:
        self._request_shutdown.emit()
        self._thread.quit()
        if not self._thread.wait(5000):
            log.warning("OCR-Thread reagiert nicht - wird beendet")
            self._thread.terminate()
            self._thread.wait(1000)

    @Slot(object, object)
    def _on_finished(self, result: OcrResult, report: PreprocessReport) -> None:
        self._busy = False
        self.finished.emit(result, report)

    @Slot(str)
    def _on_failed(self, message: str) -> None:
        self._busy = False
        self.failed.emit(message)
