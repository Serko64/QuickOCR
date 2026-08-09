"""Screen-Capture unter macOS.

Aufgenommen wird pro Display. Die Zuordnung QScreen -> CGDirectDisplayID laeuft
ueber ``CGDisplayBounds``, das dieselben Punkt-Koordinaten liefert, die auch Qt
als logische Geometrie meldet - eine Zuordnung ueber Reihenfolge oder Groesse
waere bei mehreren gleichen Displays mehrdeutig.

Auf Retina-Displays liefert Quartz das Bild in *nativen* Pixeln (also 2x der
Punktgroesse). Genau deshalb rechnet `ScreenInfo` mit dem gemessenen
Groessenverhaeltnis und nicht mit einem angenommenen Faktor.

Fallback ist das mitgelieferte ``screencapture``-Werkzeug: es kommt ohne
zusaetzliche Abhaengigkeiten aus und loest denselben Berechtigungsdialog aus.
"""

from __future__ import annotations

import logging
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

from quickocr.core.geometry import ScreenInfo
from quickocr.platform.base import CapturedScreen

log = logging.getLogger(__name__)


class MacScreenCapture:
    def capture_all(self, screens: list[ScreenInfo]) -> list[CapturedScreen]:
        display_ids = self._display_ids()
        captured: list[CapturedScreen] = []

        for index, screen in enumerate(screens):
            display_id = self._match_display(screen, display_ids)
            image = None

            if display_id is not None:
                image = self._grab_quartz(display_id)
            if image is None:
                image = self._grab_cli(index)
            if image is None:
                log.warning("Display %s konnte nicht aufgenommen werden", screen.name)
                continue

            actual = ScreenInfo(
                name=screen.name,
                logical=screen.logical,
                dpr=screen.dpr,
                physical_size=(image.shape[1], image.shape[0]),
            )
            captured.append(CapturedScreen(screen=actual, image=image))

        return captured

    # ------------------------------------------------------------- Quartz

    @staticmethod
    def _display_ids() -> dict[int, tuple[float, float, float, float]]:
        try:
            from Quartz import CGGetActiveDisplayList, CGDisplayBounds
        except ImportError:  # pragma: no cover
            return {}

        try:
            err, ids, count = CGGetActiveDisplayList(16, None, None)
            if err != 0:
                return {}
            result = {}
            for display_id in list(ids)[:count]:
                bounds = CGDisplayBounds(display_id)
                result[int(display_id)] = (
                    float(bounds.origin.x),
                    float(bounds.origin.y),
                    float(bounds.size.width),
                    float(bounds.size.height),
                )
            return result
        except Exception as exc:  # pragma: no cover
            log.warning("Display-Liste nicht abrufbar: %s", exc)
            return {}

    @staticmethod
    def _match_display(
        screen: ScreenInfo, displays: dict[int, tuple[float, float, float, float]]
    ) -> int | None:
        """Display anhand seiner Punkt-Geometrie zuordnen (Toleranz gegen Rundung)."""
        best: tuple[float, int] | None = None
        for display_id, (x, y, w, h) in displays.items():
            distance = (
                abs(x - screen.logical.x)
                + abs(y - screen.logical.y)
                + abs(w - screen.logical.w)
                + abs(h - screen.logical.h)
            )
            if distance <= 4 and (best is None or distance < best[0]):
                best = (distance, display_id)
        return best[1] if best else None

    @staticmethod
    def _grab_quartz(display_id: int) -> np.ndarray | None:
        try:
            from Quartz import (
                CGDisplayCreateImage,
                CGImageGetHeight,
                CGImageGetWidth,
                CGImageGetDataProvider,
                CGDataProviderCopyData,
                CGImageGetBytesPerRow,
            )
        except ImportError:  # pragma: no cover
            return None

        try:
            image_ref = CGDisplayCreateImage(display_id)
            if image_ref is None:
                # Fast immer: die Bildschirmaufnahme-Berechtigung fehlt.
                log.warning("CGDisplayCreateImage lieferte nichts (Berechtigung?)")
                return None

            width = CGImageGetWidth(image_ref)
            height = CGImageGetHeight(image_ref)
            stride = CGImageGetBytesPerRow(image_ref)
            data = CGDataProviderCopyData(CGImageGetDataProvider(image_ref))

            buffer = np.frombuffer(bytes(data), dtype=np.uint8)
            # Quartz padded Zeilen auf ein Vielfaches - deshalb ueber stride
            # indizieren und erst danach auf die echte Breite beschneiden.
            buffer = buffer[: stride * height].reshape((height, stride // 4, 4))
            return np.ascontiguousarray(buffer[:, :width, :3])
        except Exception as exc:  # pragma: no cover
            log.warning("Quartz-Aufnahme fehlgeschlagen: %s", exc)
            return None

    # ---------------------------------------------------------------- CLI

    @staticmethod
    def _grab_cli(index: int) -> np.ndarray | None:
        """``screencapture -D`` zaehlt Displays ab 1 in der Reihenfolge des Systems."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "screen.png"
            try:
                subprocess.run(
                    ["/usr/sbin/screencapture", "-x", "-o", "-D", str(index + 1), str(target)],
                    check=True,
                    capture_output=True,
                    timeout=15,
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as exc:
                log.warning("screencapture fehlgeschlagen: %s", exc)
                return None

            if not target.exists():
                return None
            return cv2.imread(str(target), cv2.IMREAD_COLOR)

    def close(self) -> None:
        return None
