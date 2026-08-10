"""Per-monitor DPI awareness.

Must run **before** the first Qt object exists. Without this call, Windows
scales the process itself ("DPI virtualization"): Qt then sees fake
coordinates while screen capture returns real pixels - exactly the offset
that makes selections miss on mixed monitor scaling.
"""

from __future__ import annotations

import ctypes
import logging
import sys

log = logging.getLogger(__name__)

DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = ctypes.c_void_p(-4)
PROCESS_PER_MONITOR_DPI_AWARE = 2


def enable_dpi_awareness() -> bool:
    """Mark the process as Per-Monitor DPI Aware v2. Idempotent."""
    if sys.platform != "win32":
        return False

    try:
        user32 = ctypes.windll.user32
    except AttributeError:  # pragma: no cover
        return False

    # Windows 10 1703+ - the only context that gets mixed scaling right.
    try:
        if user32.SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2):
            log.debug("DPI awareness: Per-Monitor v2")
            return True
    except AttributeError:
        pass

    # Windows 8.1 - 10 before 1703
    try:
        if ctypes.windll.shcore.SetProcessDpiAwareness(PROCESS_PER_MONITOR_DPI_AWARE) == 0:
            log.debug("DPI awareness: Per-Monitor (shcore)")
            return True
    except (AttributeError, OSError):
        pass

    try:
        # Last resort: system-wide awareness. Better than virtualization, but
        # not pixel-accurate with mixed DPI.
        if user32.SetProcessDPIAware():
            log.warning("Only system-wide DPI awareness available (older Windows version)")
            return True
    except AttributeError:
        pass

    log.warning("Could not set DPI awareness")
    return False
