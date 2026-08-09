"""Aus erkannten Textzeilen einen sinnvollen Fliesstext bauen.

RapidOCR liefert Zeilen in Detektionsreihenfolge, nicht in Lesereihenfolge, und
kennt keine Absaetze. Diese Datei stellt die Lesereihenfolge her und entscheidet,
wo ein echter Zeilenumbruch hingehoert und wo nur ein Umbruch durch die
Spaltenbreite vorlag.

Bewusst Qt-frei und ohne Seiteneffekte, damit direkt testbar.
"""

from __future__ import annotations

import re

from quickocr.core.ocr.engine import TextLine

#: Ein Zeilenende hier bedeutet: der Satz war zu Ende, Umbruch bleibt erhalten.
_SENTENCE_END = re.compile(r"[.!?:;)\]}…\"'“”»«]\s*$")
#: Trennstrich am Zeilenende - typisch fuer Blocksatz in PDFs und Zeitungen.
_HYPHEN_END = re.compile(r"(\w)[-‐‑]$")


def _rows(lines: list[TextLine], tolerance: float = 0.6) -> list[list[TextLine]]:
    """Zeilen zu visuellen Textzeilen gruppieren.

    Zwei Fragmente gehoeren in dieselbe Zeile, wenn sich ihre vertikalen
    Bereiche deutlich ueberlappen - das faengt nebeneinanderstehende Kaesten
    (z.B. Tabellenzellen) korrekt als eine Zeile ein.
    """
    known = [ln for ln in lines if ln.box]
    unknown = [ln for ln in lines if not ln.box]

    ordered = sorted(known, key=lambda ln: (ln.top, ln.left))
    rows: list[list[TextLine]] = []

    for line in ordered:
        placed = False
        for row in rows:
            ref = row[0]
            limit = max(ref.height, line.height, 1.0) * tolerance
            if abs(line.top - ref.top) <= limit:
                row.append(line)
                placed = True
                break
        if not placed:
            rows.append([line])

    for row in rows:
        row.sort(key=lambda ln: ln.left)

    # Zeilen ohne Box (Modell lieferte keine Koordinaten) hinten anhaengen,
    # statt sie stillschweigend zu verlieren.
    rows.extend([ln] for ln in unknown)
    return rows


def assemble(lines: list[TextLine], mode: str = "smart") -> str:
    """Zeilen zu einem Text zusammensetzen.

    * ``newline`` - jede visuelle Zeile bleibt eine Zeile (originalgetreu)
    * ``space``   - alles zu einem Absatz (gut fuer einzelne Saetze)
    * ``smart``   - Umbrueche nur dort, wo sie inhaltlich hingehoeren
    """
    texts = [" ".join(part.text.strip() for part in row if part.text.strip()) for row in _rows(lines)]
    texts = [t for t in texts if t]
    if not texts:
        return ""

    if mode == "space":
        return " ".join(texts)
    if mode == "newline":
        return "\n".join(texts)

    return _smart_join(texts)


def _smart_join(texts: list[str]) -> str:
    out = texts[0]
    for nxt in texts[1:]:
        prev = out.rstrip()

        hyphen = _HYPHEN_END.search(prev)
        if hyphen and nxt[:1].islower():
            # Silbentrennung aufloesen: "Bei-\nspiel" -> "Beispiel"
            out = prev[:-1] + nxt
            continue

        wrapped = not _SENTENCE_END.search(prev) and (nxt[:1].islower() or nxt[:1].isdigit())
        out = f"{prev} {nxt}" if wrapped else f"{prev}\n{nxt}"
    return out


def normalize(text: str) -> str:
    """Aufraeumen vor dem Kopieren: keine Trailing-Spaces, keine Leerzeilenwueste."""
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    cleaned: list[str] = []
    for line in lines:
        if not line and cleaned and not cleaned[-1]:
            continue  # hoechstens eine Leerzeile am Stueck
        cleaned.append(line)
    return "\n".join(cleaned).strip()
