"""Build sensible flowing text from recognized text lines.

RapidOCR returns lines in detection order, not reading order, and has no
concept of paragraphs. This file restores reading order and decides where a
line break is a real one versus just a wrap caused by column width.

Deliberately Qt-free and side-effect-free, so it's directly testable.
"""

from __future__ import annotations

import re

from quickocr.core.ocr.engine import TextLine

#: A line ending here means the sentence was finished, so the break stays.
_SENTENCE_END = re.compile(r"[.!?:;)\]}…\"'“”»«]\s*$")
#: Hyphen at end of line - typical for justified text in PDFs and newspapers.
_HYPHEN_END = re.compile(r"(\w)[-‐‑]$")


def _rows(lines: list[TextLine], tolerance: float = 0.6) -> list[list[TextLine]]:
    """Group lines into visual text rows.

    Two fragments belong to the same row if their vertical ranges overlap
    significantly - this correctly captures side-by-side boxes (e.g. table
    cells) as a single row.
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

    # Append lines without a box (model returned no coordinates) at the end
    # instead of silently dropping them.
    rows.extend([ln] for ln in unknown)
    return rows


def assemble(lines: list[TextLine], mode: str = "smart") -> str:
    """Assemble lines into text.

    * ``newline`` - each visual row stays its own line (verbatim)
    * ``space``   - everything becomes one paragraph (good for single sentences)
    * ``smart``   - breaks only where they belong semantically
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
            # Resolve hyphenation: "exam-\nple" -> "example"
            out = prev[:-1] + nxt
            continue

        wrapped = not _SENTENCE_END.search(prev) and (nxt[:1].islower() or nxt[:1].isdigit())
        out = f"{prev} {nxt}" if wrapped else f"{prev}\n{nxt}"
    return out


def normalize(text: str) -> str:
    """Clean up before copying: no trailing spaces, no runs of blank lines."""
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    cleaned: list[str] = []
    for line in lines:
        if not line and cleaned and not cleaned[-1]:
            continue  # at most one blank line in a row
        cleaned.append(line)
    return "\n".join(cleaned).strip()
