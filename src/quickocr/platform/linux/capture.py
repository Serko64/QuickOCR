"""Screen capture on Linux (X11) via ``mss``.

On Linux, ``mss`` talks directly to the X server (XRandR/XShm) and doesn't
return stable monitor names in the process - unlike Windows
(``\\.\DISPLAY1``) or macOS (CGDirectDisplayID). QScreen -> mss monitor
mapping therefore runs on geometry (position + size), just like on macOS,
tolerant of minimal rounding noise.

Unlike Windows and macOS, X11 has no unified per-monitor DPI model: most X11
desktops scale either globally or not at all. The measured size ratio in
`ScreenInfo` already accounts for this as long as Qt and mss see the same
scaling state - with mixed scaling across multiple monitors this is
fundamentally less accurate under X11 than on Windows/macOS, because X11
provides no reliable source for it.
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
        # Index 0 in mss is the virtual combined screen across all monitors -
        # capture only needs the individual monitors.
        monitors = grabber.monitors[1:]
        captured: list[CapturedScreen] = []

        for screen in screens:
            region = self._match_region(screen, monitors)
            if region is None:
                log.warning("No X11 monitor found for %s - skipping", screen.name)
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
