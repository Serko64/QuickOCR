"""OCR-Engine: haelt genau eine RapidOCR-Instanz warm und liefert Text.

Diese Klasse ist bewusst Qt-frei. Threading, Signale und UI liegen in
`core.ocr.worker`; hier steht nur die reine Inferenz.
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np

from quickocr.core.config.settings import Settings, models_dir
from quickocr.core.ocr import models as model_registry
from quickocr.core.ocr.models import ResolvedModel

log = logging.getLogger(__name__)


@dataclass
class TextLine:
    text: str
    confidence: float
    #: Bounding-Box als 4 Punkte (x, y) im Bild des OCR-Aufrufs
    box: list[tuple[float, float]] = field(default_factory=list)

    @property
    def top(self) -> float:
        return min((p[1] for p in self.box), default=0.0)

    @property
    def left(self) -> float:
        return min((p[0] for p in self.box), default=0.0)

    @property
    def height(self) -> float:
        if not self.box:
            return 0.0
        ys = [p[1] for p in self.box]
        return max(ys) - min(ys)


@dataclass
class OcrResult:
    lines: list[TextLine]
    duration_ms: int
    model_label: str

    @property
    def is_empty(self) -> bool:
        return not any(line.text.strip() for line in self.lines)

    @property
    def mean_confidence(self) -> float:
        scores = [line.confidence for line in self.lines if line.text.strip()]
        return sum(scores) / len(scores) if scores else 0.0


class OcrError(RuntimeError):
    """Modell konnte nicht geladen oder Inferenz nicht ausgefuehrt werden."""


def _default_threads() -> int:
    """Threadzahl fuer onnxruntime.

    Messung auf einem 6-Kern-Rechner: eine feste, moderate Zahl war spuerbar
    stabiler als das Default `-1` (das alle logischen Kerne nimmt und dabei
    mit dem UI-Thread konkurriert).
    """
    cores = os.cpu_count() or 4
    return max(2, min(8, cores))


class OcrEngine:
    """Laedt das Modell genau einmal und haelt die ONNX-Session im Speicher."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._ocr = None  # rapidocr.RapidOCR, lazy
        self._resolved: ResolvedModel | None = None
        self._model_root = models_dir()

    # -------------------------------------------------------------- Zustand

    @property
    def resolved(self) -> ResolvedModel:
        if self._resolved is None:
            self._resolved = model_registry.resolve(
                self._settings.model_tier, self._settings.language
            )
        return self._resolved

    @property
    def is_loaded(self) -> bool:
        return self._ocr is not None

    def model_label(self) -> str:
        r = self.resolved
        return f"{r.ocr_version} {r.rec_model_type} / {r.language.label}"

    def is_cached(self) -> bool:
        """Liegen die Modelldateien schon lokal? Bestimmt, ob ein Download noetig ist."""
        if not self._model_root.exists():
            return False
        names = [p.name for p in self._model_root.rglob("*.onnx")]
        return all(any(token in name for name in names) for token in self.resolved.cache_tokens)

    def apply_settings(self, settings: Settings) -> bool:
        """Neue Settings uebernehmen. Gibt True zurueck, wenn ein Reload noetig ist."""
        old = self._settings
        self._settings = settings
        needs_reload = (
            old.model_tier != settings.model_tier
            or old.language != settings.language
            or old.execution_provider != settings.execution_provider
        )
        if needs_reload:
            self.unload()
            self._resolved = None
        return needs_reload

    def unload(self) -> None:
        self._ocr = None

    # --------------------------------------------------------------- Laden

    def load(self, progress: Callable[[str], None] | None = None) -> None:
        """Modell laden (und beim ersten Mal herunterladen). Idempotent."""
        if self._ocr is not None:
            return

        def report(msg: str) -> None:
            log.info("%s", msg)
            if progress:
                progress(msg)

        resolved = self.resolved
        if not self.is_cached():
            report(f"Lade OCR-Modell herunter ({resolved.tier.label}) ...")
        else:
            report("OCR-Modell wird initialisiert ...")

        self._model_root.mkdir(parents=True, exist_ok=True)

        try:
            from rapidocr import RapidOCR
        except ImportError as exc:  # pragma: no cover - Abhaengigkeit fehlt
            raise OcrError(f"rapidocr ist nicht installiert: {exc}") from exc

        params = resolved.to_rapidocr_params(
            use_cls=self._settings.model_tier != "fast",
            threads=_default_threads(),
        )
        # Modelle in unserem eigenen Cache ablegen, nicht in site-packages -
        # sonst gingen sie bei jedem Update der Anwendung verloren.
        params["Global.model_root_dir"] = str(self._model_root)
        params.update(self._provider_params())

        started = time.time()
        try:
            self._ocr = RapidOCR(params=params)
        except Exception as exc:
            raise OcrError(self._explain_load_failure(exc)) from exc

        log.info(
            "Modell geladen: %s in %.2f s (%s)",
            self.model_label(),
            time.time() - started,
            self._model_root,
        )
        report("OCR-Modell bereit.")

    def _provider_params(self) -> dict[str, object]:
        """GPU-Beschleunigung nur, wenn ausdruecklich gewuenscht und verfuegbar."""
        mode = self._settings.execution_provider
        if mode == "cpu":
            return {}

        try:
            import onnxruntime as ort

            available = set(ort.get_available_providers())
        except Exception:  # pragma: no cover
            return {}

        if "DmlExecutionProvider" in available:
            return {"EngineConfig.onnxruntime.use_dml": True}
        if "CUDAExecutionProvider" in available:
            return {"EngineConfig.onnxruntime.use_cuda": True}
        if "CoreMLExecutionProvider" in available:
            return {
                "EngineConfig.onnxruntime.use_coreml": True,
                "EngineConfig.onnxruntime.coreml_ep_cfg.ModelCacheDirectory": str(
                    self._model_root / "coreml"
                ),
            }
        if mode == "gpu":
            log.warning("Keine GPU-Provider verfuegbar - CPU wird verwendet.")
        return {}

    @staticmethod
    def _explain_load_failure(exc: Exception) -> str:
        text = str(exc).lower()
        if any(k in text for k in ("connection", "timed out", "resolve", "network", "ssl")):
            return (
                "Das OCR-Modell konnte nicht heruntergeladen werden. "
                "Pruefe die Internetverbindung - der Download ist nur beim ersten "
                "Start noetig, danach arbeitet QuickOCR vollstaendig offline."
            )
        if "sha256" in text or "checksum" in text:
            return (
                "Die heruntergeladene Modelldatei ist beschaedigt. "
                f"Loesche den Ordner {models_dir()} und starte QuickOCR neu."
            )
        return f"OCR-Modell konnte nicht geladen werden: {exc}"

    # ------------------------------------------------------------ Inferenz

    def run(self, image: np.ndarray) -> OcrResult:
        """OCR auf einem BGR-Bild ausfuehren. Blockiert - gehoert in den Worker-Thread."""
        if image is None or image.size == 0:
            return OcrResult(lines=[], duration_ms=0, model_label=self.model_label())

        self.load()
        assert self._ocr is not None

        started = time.time()
        try:
            raw = self._ocr(image)
        except Exception as exc:
            raise OcrError(f"OCR fehlgeschlagen: {exc}") from exc
        duration_ms = int((time.time() - started) * 1000)

        return OcrResult(
            lines=self._to_lines(raw),
            duration_ms=duration_ms,
            model_label=self.model_label(),
        )

    @staticmethod
    def _to_lines(raw: object) -> list[TextLine]:
        """RapidOCR-Ausgabe in unsere Struktur uebersetzen.

        Die Ausgabe ist je nach aktivierten Teilschritten unterschiedlich
        befuellt; fehlende Felder werden hier neutral behandelt statt zu werfen.
        """
        texts = getattr(raw, "txts", None)
        if not texts:
            return []

        scores = getattr(raw, "scores", None) or []
        boxes = getattr(raw, "boxes", None)

        lines: list[TextLine] = []
        for idx, text in enumerate(texts):
            box: list[tuple[float, float]] = []
            if boxes is not None and idx < len(boxes):
                try:
                    box = [(float(p[0]), float(p[1])) for p in boxes[idx]]
                except (TypeError, IndexError, ValueError):
                    box = []
            confidence = float(scores[idx]) if idx < len(scores) else 0.0
            lines.append(TextLine(text=str(text), confidence=confidence, box=box))
        return lines


def clear_model_cache() -> int:
    """Alle geladenen Modelldateien loeschen. Gibt die Zahl der Dateien zurueck."""
    root: Path = models_dir()
    if not root.exists():
        return 0
    count = 0
    for path in sorted(root.rglob("*"), reverse=True):
        try:
            if path.is_file():
                path.unlink()
                count += 1
            elif path.is_dir():
                path.rmdir()
        except OSError as exc:
            log.warning("Konnte %s nicht loeschen: %s", path, exc)
    return count
