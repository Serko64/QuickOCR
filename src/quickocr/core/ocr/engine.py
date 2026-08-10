"""OCR engine: keeps a single RapidOCR instance warm and returns text.

This class is deliberately Qt-free. Threading, signals, and UI live in
`core.ocr.worker`; this file holds only the plain inference logic.
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PySide6.QtCore import QCoreApplication

from quickocr.core.config.settings import Settings, models_dir
from quickocr.core.ocr import models as model_registry
from quickocr.core.ocr.models import ResolvedModel, tr_tier_label

log = logging.getLogger(__name__)


@dataclass
class TextLine:
    text: str
    confidence: float
    #: Bounding box as 4 points (x, y) in the OCR call's image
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
    """Model could not be loaded or inference could not be run."""


def _default_threads() -> int:
    """Thread count for onnxruntime.

    Measured on a 6-core machine: a fixed, moderate number was noticeably
    more stable than the default `-1` (which grabs all logical cores and
    ends up competing with the UI thread).
    """
    cores = os.cpu_count() or 4
    return max(2, min(8, cores))


class OcrEngine:
    """Loads the model exactly once and keeps the ONNX session in memory."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._ocr = None  # rapidocr.RapidOCR, lazy
        self._resolved: ResolvedModel | None = None
        self._model_root = models_dir()

    # ---------------------------------------------------------------- State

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
        """Are the model files already local? Determines whether a download is needed."""
        if not self._model_root.exists():
            return False
        names = [p.name for p in self._model_root.rglob("*.onnx")]
        return all(any(token in name for name in names) for token in self.resolved.cache_tokens)

    def apply_settings(self, settings: Settings) -> bool:
        """Apply new settings. Returns True if a reload is needed."""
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

    # ------------------------------------------------------------- Loading

    def load(self, progress: Callable[[str], None] | None = None) -> None:
        """Load the model (downloading it on first use). Idempotent."""
        if self._ocr is not None:
            return

        def report(msg: str) -> None:
            log.info("%s", msg)
            if progress:
                progress(msg)

        resolved = self.resolved
        if not self.is_cached():
            report(
                QCoreApplication.translate("OcrEngine", "Lade OCR-Modell herunter ({0}) ...").format(
                    tr_tier_label(resolved.tier)
                )
            )
        else:
            report(QCoreApplication.translate("OcrEngine", "OCR-Modell wird initialisiert ..."))

        self._model_root.mkdir(parents=True, exist_ok=True)

        try:
            from rapidocr import RapidOCR
        except ImportError as exc:  # pragma: no cover - dependency missing
            raise OcrError(
                QCoreApplication.translate("OcrEngine", "rapidocr ist nicht installiert: {0}").format(
                    exc
                )
            ) from exc

        params = resolved.to_rapidocr_params(
            use_cls=self._settings.model_tier != "fast",
            threads=_default_threads(),
        )
        # Store models in our own cache, not in site-packages - otherwise
        # they'd be lost on every app update.
        params["Global.model_root_dir"] = str(self._model_root)
        params.update(self._provider_params())

        started = time.time()
        try:
            self._ocr = RapidOCR(params=params)
        except Exception as exc:
            raise OcrError(self._explain_load_failure(exc)) from exc

        log.info(
            "Model loaded: %s in %.2f s (%s)",
            self.model_label(),
            time.time() - started,
            self._model_root,
        )
        report(QCoreApplication.translate("OcrEngine", "OCR-Modell bereit."))

    def _provider_params(self) -> dict[str, object]:
        """GPU acceleration only when explicitly requested and available."""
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
            log.warning("No GPU provider available - falling back to CPU.")
        return {}

    @staticmethod
    def _explain_load_failure(exc: Exception) -> str:
        text = str(exc).lower()
        if any(k in text for k in ("connection", "timed out", "resolve", "network", "ssl")):
            return QCoreApplication.translate(
                "OcrEngine",
                "Das OCR-Modell konnte nicht heruntergeladen werden. "
                "Pruefe die Internetverbindung - der Download ist nur beim ersten "
                "Start noetig, danach arbeitet QuickOCR vollstaendig offline.",
            )
        if "sha256" in text or "checksum" in text:
            return QCoreApplication.translate(
                "OcrEngine",
                "Die heruntergeladene Modelldatei ist beschaedigt. "
                "Loesche den Ordner {0} und starte QuickOCR neu.",
            ).format(models_dir())
        return QCoreApplication.translate(
            "OcrEngine", "OCR-Modell konnte nicht geladen werden: {0}"
        ).format(exc)

    # --------------------------------------------------------------- Inference

    def run(self, image: np.ndarray) -> OcrResult:
        """Run OCR on a BGR image. Blocks - belongs on the worker thread."""
        if image is None or image.size == 0:
            return OcrResult(lines=[], duration_ms=0, model_label=self.model_label())

        self.load()
        assert self._ocr is not None

        started = time.time()
        try:
            raw = self._ocr(image)
        except Exception as exc:
            raise OcrError(
                QCoreApplication.translate("OcrEngine", "OCR fehlgeschlagen: {0}").format(exc)
            ) from exc
        duration_ms = int((time.time() - started) * 1000)

        return OcrResult(
            lines=self._to_lines(raw),
            duration_ms=duration_ms,
            model_label=self.model_label(),
        )

    @staticmethod
    def _to_lines(raw: object) -> list[TextLine]:
        """Translate RapidOCR's output into our structure.

        The output is populated differently depending on which sub-steps are
        enabled; missing fields are handled gracefully here instead of raising.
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
    """Delete all downloaded model files. Returns the number of files removed."""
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
            log.warning("Could not delete %s: %s", path, exc)
    return count
