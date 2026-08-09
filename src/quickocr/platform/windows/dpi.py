"""Per-Monitor-DPI-Awareness.

Muss zwingend **vor** dem ersten Qt-Objekt laufen. Ohne diesen Aufruf skaliert
Windows den Prozess selbst hoch ("DPI virtualization"): Qt sieht dann gefaelschte
Koordinaten, waehrend die Screen-Capture die echten Pixel liefert - genau der
Versatz, der bei gemischten Monitor-Skalierungen die Auswahl daneben treffen
laesst.
"""

from __future__ import annotations

import ctypes
import logging
import sys

log = logging.getLogger(__name__)

DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = ctypes.c_void_p(-4)
PROCESS_PER_MONITOR_DPI_AWARE = 2


def enable_dpi_awareness() -> bool:
    """Prozess als Per-Monitor-DPI-Aware v2 markieren. Idempotent."""
    if sys.platform != "win32":
        return False

    try:
        user32 = ctypes.windll.user32
    except AttributeError:  # pragma: no cover
        return False

    # Windows 10 1703+ - der einzige Kontext, der Mischskalierung korrekt macht.
    try:
        if user32.SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2):
            log.debug("DPI-Awareness: Per-Monitor v2")
            return True
    except AttributeError:
        pass

    # Windows 8.1 - 10 vor 1703
    try:
        if ctypes.windll.shcore.SetProcessDpiAwareness(PROCESS_PER_MONITOR_DPI_AWARE) == 0:
            log.debug("DPI-Awareness: Per-Monitor (shcore)")
            return True
    except (AttributeError, OSError):
        pass

    try:
        # Letzter Ausweg: systemweite Awareness. Besser als Virtualisierung,
        # aber bei gemischtem DPI nicht pixelgenau.
        if user32.SetProcessDPIAware():
            log.warning("Nur systemweite DPI-Awareness verfuegbar (aeltere Windows-Version)")
            return True
    except AttributeError:
        pass

    log.warning("DPI-Awareness konnte nicht gesetzt werden")
    return False
