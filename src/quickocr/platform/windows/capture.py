"""Screen capture on Windows.

Captured per monitor, not the virtual desktop as a whole. The reason is the
coordinate question: Qt reports *logical* coordinates (DPI-scaled), Win32
reports *physical* ones. With mixed scaling, the two grids drift apart as
soon as you combine them into a single image.

QScreen -> monitor mapping happens via the device name (``\\.\DISPLAY1``),
which both sides use identically. That's noticeably more reliable than
matching on size or position, which would be ambiguous for two identical
monitors.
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
    """Device name -> physical rect on the virtual desktop."""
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
    """Captures all monitors via BitBlt (through ``mss``)."""

    def __init__(self) -> None:
        self._mss = None

    def _grabber(self):
        # mss instances are bound to a thread; we create it lazily on first
        # access - specifically on the thread that does the capturing.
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
                log.warning("No monitor found for %s - skipping", screen.name)
                continue

            raw = grabber.grab(region)
            # mss returns BGRA; OpenCV and RapidOCR work with BGR.
            image = np.asarray(raw, dtype=np.uint8)[:, :, :3]

            # The actual buffer size is what counts, not our expectation -
            # that's what keeps the mapping pixel-accurate even with odd
            # scaling.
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
            # Qt occasionally appends a suffix to the name ("\\.\DISPLAY1|...").
            for device, candidate in monitors.items():
                if screen.name.startswith(device) or device.startswith(screen.name):
                    rect = candidate
                    break

        if rect is None:
            # Last resort: mss numbers monitors starting at index 1, in the
            # same order Windows reports them.
            all_monitors = grabber.monitors
            if 0 <= index < len(all_monitors) - 1:
                return dict(all_monitors[index + 1])
            return None

        return {"left": rect.x, "top": rect.y, "width": rect.w, "height": rect.h}

    def close(self) -> None:
        if self._mss is not None:
            self._mss.close()
            self._mss = None
