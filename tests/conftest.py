from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Tests sollen auch ohne vorheriges `pip install -e .` laufen.
SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


@pytest.fixture
def text_image():
    """Rendert einen bekannten deutschen Text als BGR-Bild.

    Der Text enthaelt bewusst Umlaute, Eszett und Sonderzeichen - genau die
    Stellen, an denen ein falsches Sprachmodell oder eine kaputte
    Encoding-Kette auffliegt.
    """
    import numpy as np
    from PIL import Image, ImageDraw

    def render(lines: list[str], font_size: int = 16, padding: int = 12) -> np.ndarray:
        font = _load_font(font_size)
        line_height = font_size * 2
        width = 40 + max(len(line) for line in lines) * font_size
        height = padding * 2 + line_height * len(lines)

        image = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(image)
        for index, line in enumerate(lines):
            draw.text((padding, padding + index * line_height), line, fill="black", font=font)
        return np.array(image)[:, :, ::-1]  # RGB -> BGR

    return render


def _load_font(size: int):
    from PIL import ImageFont

    candidates = [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    pytest.skip("Keine skalierbare Schriftart gefunden")
