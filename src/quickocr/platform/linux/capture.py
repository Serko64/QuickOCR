"""Screen-Capture unter Linux (X11) ueber ``mss``.

``mss`` spricht auf Linux direkt mit dem X-Server (XRandR/XShm) und liefert
dabei keine stabilen Monitornamen - anders als unter Windows (``\\.\DISPLAY1``)
oder macOS (CGDirectDisplayID). Die Zuordnung QScreen -> mss-Monitor laeuft
deshalb wie bei macOS ueber die Geometrie (Position + Groesse), toleriert
gegen minimales Rundungsrauschen.

Anders als Windows und macOS kennt X11 kein einheitliches Per-Monitor-DPI-
Modell: die meisten X11-Desktops skalieren global oder gar nicht. Das
gemessene Groessenverhaeltnis in `ScreenInfo` traegt dem bereits Rechnung,
solange Qt und mss denselben Skalierungsstand sehen - bei Mischskalierung
ueber mehrere Monitore ist das unter X11 grundsaetzlich ungenauer als unter
Windows/macOS, weil X11 dafuer keine verlaessliche Quelle bereitstellt.
"""

from __future__ import annotations

import logging

import numpy as np

from quickocr.core.geometry import ScreenInfo
from quickocr.platform.base import CapturedScreen

log = logging.getLogger(__name__)


class LinuxScreenCapture:
    def __init__(self) -> None:
        self._mss = None

    def _grabber(self):
        if self._mss is None:
            import mss

            self._mss = mss.mss()
        return self._mss

    def capture_all(self, screens: list[ScreenInfo]) -> list[CapturedScreen]:
        grabber = self._grabber()
        # Index 0 ist bei mss der virtuelle Gesamtbildschirm ueber alle
        # Monitore - fuer die Aufnahme werden nur die Einzelmonitore gebraucht.
        monitors = grabber.monitors[1:]
        captured: list[CapturedScreen] = []

        for screen in screens:
            region = self._match_region(screen, monitors)
            if region is None:
                log.warning("Kein X11-Monitor fuer %s gefunden - wird uebersprungen", screen.name)
                continue

            raw = grabber.grab(region)
            image = np.asarray(raw, dtype=np.uint8)[:, :, :3]  # BGRA -> BGR

            actual = ScreenInfo(
                name=screen.name,
                logical=screen.logical,
                dpr=screen.dpr,
                physical_size=(image.shape[1], image.shape[0]),
            )
            captured.append(CapturedScreen(screen=actual, image=np.ascontiguousarray(image)))

        return captured

    @staticmethod
    def _match_region(screen: ScreenInfo, monitors: list[dict]) -> dict | None:
        best: tuple[float, dict] | None = None
        for monitor in monitors:
            distance = (
                abs(monitor["left"] - screen.logical.x)
                + abs(monitor["top"] - screen.logical.y)
                + abs(monitor["width"] - screen.logical.w)
                + abs(monitor["height"] - screen.logical.h)
            )
            if distance <= 4 and (best is None or distance < best[0]):
                best = (distance, monitor)
        return best[1] if best else None

    def close(self) -> None:
        if self._mss is not None:
            self._mss.close()
            self._mss = None
