"""Screen-Capture unter Windows.

Aufgenommen wird pro Monitor, nicht der virtuelle Desktop am Stueck. Der Grund
ist die Koordinatenfrage: Qt liefert *logische* Koordinaten (DPI-skaliert),
Win32 liefert *physische*. Bei gemischter Skalierung laufen beide Raster
auseinander, sobald man sie in einem gemeinsamen Bild zusammenfasst.

Die Zuordnung QScreen -> Monitor passiert ueber den Geraetenamen
(``\\.\DISPLAY1``), den beide Seiten identisch verwenden. Das ist deutlich
stabiler als ein Abgleich ueber Groesse oder Position, der bei zwei baugleichen
Monitoren mehrdeutig waere.
"""

from __future__ import annotations

import ctypes
import logging
from ctypes import wintypes

import numpy as np

from quickocr.core.geometry import Rect, ScreenInfo
from quickocr.platform.base import CapturedScreen

log = logging.getLogger(__name__)


class _MONITORINFOEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
        ("szDevice", wintypes.WCHAR * 32),
    ]


_MONITOR_ENUM_PROC = ctypes.WINFUNCTYPE(
    wintypes.BOOL,
    wintypes.HMONITOR,
    wintypes.HDC,
    ctypes.POINTER(wintypes.RECT),
    wintypes.LPARAM,
)


def enumerate_monitors() -> dict[str, Rect]:
    """Geraetename -> physisches Rechteck im virtuellen Desktop."""
    user32 = ctypes.windll.user32
    found: dict[str, Rect] = {}

    def callback(hmonitor, _hdc, _rect, _lparam):
        info = _MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(_MONITORINFOEXW)
        if user32.GetMonitorInfoW(hmonitor, ctypes.byref(info)):
            r = info.rcMonitor
            found[info.szDevice] = Rect(r.left, r.top, r.right - r.left, r.bottom - r.top)
        return True

    user32.EnumDisplayMonitors(None, None, _MONITOR_ENUM_PROC(callback), 0)
    return found


class WindowsScreenCapture:
    """Nimmt alle Monitore per BitBlt auf (via ``mss``)."""

    def __init__(self) -> None:
        self._mss = None

    def _grabber(self):
        # mss-Instanzen sind an einen Thread gebunden; wir legen sie erst beim
        # ersten Zugriff an - und zwar in dem Thread, der auch aufnimmt.
        if self._mss is None:
            import mss

            self._mss = mss.mss()
        return self._mss

    def capture_all(self, screens: list[ScreenInfo]) -> list[CapturedScreen]:
        monitors = enumerate_monitors()
        grabber = self._grabber()
        captured: list[CapturedScreen] = []

        for index, screen in enumerate(screens):
            region = self._region_for(screen, monitors, grabber, index)
            if region is None:
                log.warning("Kein Monitor fuer %s gefunden - wird uebersprungen", screen.name)
                continue

            raw = grabber.grab(region)
            # mss liefert BGRA; OpenCV und RapidOCR arbeiten mit BGR.
            image = np.asarray(raw, dtype=np.uint8)[:, :, :3]

            # Die tatsaechliche Buffergroesse zaehlt, nicht unsere Erwartung -
            # so bleibt das Mapping auch bei krummer Skalierung pixelgenau.
            actual = ScreenInfo(
                name=screen.name,
                logical=screen.logical,
                dpr=screen.dpr,
                physical_size=(image.shape[1], image.shape[0]),
            )
            captured.append(CapturedScreen(screen=actual, image=np.ascontiguousarray(image)))

        return captured

    @staticmethod
    def _region_for(
        screen: ScreenInfo, monitors: dict[str, Rect], grabber, index: int
    ) -> dict[str, int] | None:
        rect = monitors.get(screen.name)

        if rect is None:
            # Qt haengt gelegentlich einen Zusatz an den Namen ("\\.\DISPLAY1|...").
            for device, candidate in monitors.items():
                if screen.name.startswith(device) or device.startswith(screen.name):
                    rect = candidate
                    break

        if rect is None:
            # Letzter Ausweg: mss zaehlt Monitore ab Index 1 in derselben
            # Reihenfolge, in der Windows sie meldet.
            all_monitors = grabber.monitors
            if 0 <= index < len(all_monitors) - 1:
                return dict(all_monitors[index + 1])
            return None

        return {"left": rect.x, "top": rect.y, "width": rect.w, "height": rect.h}

    def close(self) -> None:
        if self._mss is not None:
            self._mss.close()
            self._mss = None
