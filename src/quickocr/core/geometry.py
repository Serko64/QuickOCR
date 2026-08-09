"""Koordinaten-Mathematik fuer Multi-Monitor-Setups mit gemischtem DPI.

Bewusst frei von Qt-Imports, damit die Logik ohne laufende GUI testbar ist.
Qt-Screens werden in `ui.overlay` bzw. `platform.*` in `ScreenInfo` uebersetzt.

Zwei Koordinatensysteme:

* **logisch**  - was Qt liefert. Virtueller Desktop, DPI-skaliert. Kann negative
  Werte haben (Monitor links/oberhalb des Hauptmonitors).
* **physisch** - echte Pixel im aufgenommenen Buffer. Pro Monitor ein eigener
  Buffer, denn bei gemischtem DPI gibt es kein einheitliches globales Pixelraster.

Das Mapping benutzt absichtlich `physical_size / logical_size` statt des reinen
devicePixelRatio: bei krummen Skalierungen (125 %, 150 %) rundet Qt die logische
Groesse, und nur das echte Groessenverhaeltnis trifft den Buffer pixelgenau.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    @property
    def right(self) -> int:
        return self.x + self.w

    @property
    def bottom(self) -> int:
        return self.y + self.h

    @property
    def is_empty(self) -> bool:
        return self.w <= 0 or self.h <= 0

    def intersect(self, other: "Rect") -> "Rect":
        x = max(self.x, other.x)
        y = max(self.y, other.y)
        r = min(self.right, other.right)
        b = min(self.bottom, other.bottom)
        return Rect(x, y, max(0, r - x), max(0, b - y))

    def translated(self, dx: int, dy: int) -> "Rect":
        return Rect(self.x + dx, self.y + dy, self.w, self.h)

    def as_tuple(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.w, self.h)

    @staticmethod
    def from_points(x1: float, y1: float, x2: float, y2: float) -> "Rect":
        """Normalisiertes Rechteck aus zwei Drag-Endpunkten (beliebige Reihenfolge)."""
        left, right = sorted((x1, x2))
        top, bottom = sorted((y1, y2))
        return Rect(
            int(round(left)),
            int(round(top)),
            int(round(right) - round(left)),
            int(round(bottom) - round(top)),
        )


@dataclass(frozen=True)
class ScreenInfo:
    """Ein physischer Monitor mit seinem logischen Platz im virtuellen Desktop."""

    name: str
    logical: Rect
    dpr: float
    physical_size: tuple[int, int]

    @property
    def scale_x(self) -> float:
        return self.physical_size[0] / self.logical.w if self.logical.w else 1.0

    @property
    def scale_y(self) -> float:
        return self.physical_size[1] / self.logical.h if self.logical.h else 1.0

    def to_physical(self, logical_rect: Rect) -> Rect:
        """Logisches Rechteck (virtuelle Desktop-Koordinaten) -> Pixel in diesem Buffer.

        Der Anteil ausserhalb dieses Monitors wird abgeschnitten. Das Ergebnis ist
        auf die Buffergroesse geklemmt, damit ein Crop nie out-of-bounds laeuft.
        """
        local = logical_rect.intersect(self.logical).translated(-self.logical.x, -self.logical.y)
        if local.is_empty:
            return Rect(local.x, local.y, 0, 0)

        px = int(round(local.x * self.scale_x))
        py = int(round(local.y * self.scale_y))
        pr = int(round(local.right * self.scale_x))
        pb = int(round(local.bottom * self.scale_y))

        max_w, max_h = self.physical_size
        px = max(0, min(px, max_w))
        py = max(0, min(py, max_h))
        pr = max(px, min(pr, max_w))
        pb = max(py, min(pb, max_h))
        return Rect(px, py, pr - px, pb - py)

    def contains(self, x: float, y: float) -> bool:
        return self.logical.x <= x < self.logical.right and self.logical.y <= y < self.logical.bottom


@dataclass(frozen=True)
class SelectionPart:
    """Ein Teil der Auswahl, der auf genau einem Monitor liegt.

    `source` ist der Crop im Monitor-Buffer, `dest` die Position im Ergebnisbild.
    Bei einer Auswahl auf nur einem Monitor gibt es genau einen Part und
    `source.w/h == dest.w/h` (kein Resize noetig).
    """

    screen: ScreenInfo
    source: Rect
    dest: Rect


class VirtualDesktop:
    """Alle Monitore zusammen. Uebersetzt eine logische Auswahl in Buffer-Crops."""

    def __init__(self, screens: list[ScreenInfo]) -> None:
        if not screens:
            raise ValueError("VirtualDesktop braucht mindestens einen Monitor")
        self.screens = list(screens)

    @property
    def bounds(self) -> Rect:
        left = min(s.logical.x for s in self.screens)
        top = min(s.logical.y for s in self.screens)
        right = max(s.logical.right for s in self.screens)
        bottom = max(s.logical.bottom for s in self.screens)
        return Rect(left, top, right - left, bottom - top)

    def screen_at(self, x: float, y: float) -> ScreenInfo | None:
        for screen in self.screens:
            if screen.contains(x, y):
                return screen
        return None

    def output_scale(self, selection: Rect) -> float:
        """Aufloesung des Ergebnisbilds: das schaerfste beteiligte Display gewinnt.

        Ein Retina-Anteil wird dadurch nicht heruntergerechnet - das waere genau
        der Qualitaetsverlust, den wir bei kleiner Schrift nicht gebrauchen koennen.
        """
        touched = [s for s in self.screens if not selection.intersect(s.logical).is_empty]
        if not touched:
            return 1.0
        return max(max(s.scale_x, s.scale_y) for s in touched)

    def split(self, selection: Rect) -> list[SelectionPart]:
        """Zerlegt eine logische Auswahl in Crops pro Monitor.

        Monitoruebergreifende Auswahl wird auf `output_scale` normalisiert, damit
        die Teile im Ergebnisbild luecken- und versatzfrei zusammenpassen.
        """
        if selection.is_empty:
            return []

        scale = self.output_scale(selection)
        parts: list[SelectionPart] = []

        for screen in self.screens:
            overlap = selection.intersect(screen.logical)
            if overlap.is_empty:
                continue

            source = screen.to_physical(overlap)
            if source.is_empty:
                continue

            # Zielposition relativ zur Auswahl, im Raster des Ergebnisbilds.
            dx = int(round((overlap.x - selection.x) * scale))
            dy = int(round((overlap.y - selection.y) * scale))
            dw = int(round((overlap.right - selection.x) * scale)) - dx
            dh = int(round((overlap.bottom - selection.y) * scale)) - dy
            if dw <= 0 or dh <= 0:
                continue

            parts.append(SelectionPart(screen=screen, source=source, dest=Rect(dx, dy, dw, dh)))

        return parts

    def output_size(self, selection: Rect) -> tuple[int, int]:
        """Groesse des zusammengesetzten Ergebnisbilds in Pixeln."""
        parts = self.split(selection)
        if not parts:
            return (0, 0)
        return (
            max(p.dest.right for p in parts),
            max(p.dest.bottom for p in parts),
        )
