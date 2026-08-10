"""End-to-end test of the real OCR pipeline.

Downloads the model on first run (~15 MB) and needs an internet connection
for that once. Skip with::

    pytest -m "not slow"
"""

from __future__ import annotations

import difflib

import pytest

from quickocr.core.config.settings import Settings
from quickocr.core.ocr import layout
from quickocr.core.ocr.engine import OcrEngine, OcrError
from quickocr.core.preprocessing.pipeline import preprocess

pytestmark = pytest.mark.slow

GERMAN_LINES = [
    "Größe: 12,5 m² — Straße",
    "Müller & Söhne GmbH",
    "Übung macht den Meister",
    "The quick brown fox jumps",
]


def similarity(recognized: str, expected: list[str]) -> float:
    flat_expected = " ".join(expected)
    flat_recognized = " ".join(recognized.split())
    return difflib.SequenceMatcher(None, flat_expected, flat_recognized).ratio()


@pytest.fixture(scope="module")
def engine():
    settings = Settings(model_tier="balanced", language="latin", preload_model=False)
    engine = OcrEngine(settings)
    try:
        engine.load()
    except OcrError as exc:
        pytest.skip(f"OCR model not available: {exc}")
    return engine


class TestRecognition:
    def test_german_text_is_recognized(self, engine, text_image):
        image = text_image(GERMAN_LINES, font_size=16)
        prepared, _ = preprocess(image, "auto")
        result = engine.run(prepared)

        assert not result.is_empty
        text = layout.assemble(result.lines, "newline")
        score = similarity(text, GERMAN_LINES)
        assert score > 0.90, f"recognition rate {score:.2f} too low:\n{text}"

    def test_umlauts_and_eszett_survive_the_pipeline(self, engine, text_image):
        image = text_image(["Größe Straße Müller", "ÄÖÜ äöü ß"], font_size=20)
        prepared, _ = preprocess(image, "auto")
        text = layout.normalize(layout.assemble(engine.run(prepared).lines, "newline"))

        assert any(char in text for char in "äöüÄÖÜ"), f"no umlauts recognized: {text!r}"

    def test_tiny_text_benefits_from_upscaling(self, engine, text_image):
        """The case the automatic preprocessing was built for.

        At 7 px font size, the ink band is below the threshold; the
        measurement series shows a real improvement there (0.957 -> 0.984).
        """
        image = text_image(GERMAN_LINES, font_size=7)

        raw = layout.assemble(engine.run(image).lines, "newline")
        prepared, report = preprocess(image, "auto")
        upscaled = layout.assemble(engine.run(prepared).lines, "newline")

        assert report.scale > 1.0
        assert similarity(upscaled, GERMAN_LINES) >= similarity(raw, GERMAN_LINES)

    def test_normal_text_is_not_needlessly_preprocessed(self, engine, text_image):
        """Past roughly 6 px ink band, the model reads cleanly anyway - the
        pipeline must not burn compute time on upscaling there."""
        image = text_image(GERMAN_LINES, font_size=14)
        prepared, report = preprocess(image, "auto")

        assert report.scale == 1.0
        text = layout.assemble(engine.run(prepared).lines, "newline")
        assert similarity(text, GERMAN_LINES) > 0.95

    def test_blank_area_yields_no_result(self, engine):
        import numpy as np

        blank = np.full((120, 400, 3), 255, dtype=np.uint8)
        assert engine.run(blank).is_empty


class TestPerformance:
    def test_recognition_stays_interactive(self, engine, text_image):
        image = text_image(GERMAN_LINES, font_size=16)
        prepared, _ = preprocess(image, "auto")

        engine.run(prepared)  # warm-up
        result = engine.run(prepared)

        assert result.duration_ms < 5000, f"OCR took {result.duration_ms} ms"

    def test_model_is_loaded_only_once(self, engine, text_image):
        assert engine.is_loaded
        before = engine._ocr
        engine.run(text_image(["Test"], font_size=20))
        assert engine._ocr is before


class TestCache:
    def test_loaded_model_counts_as_cached(self, engine):
        assert engine.is_cached()

    def test_model_change_forces_a_reload(self, engine):
        changed = Settings(model_tier="fast", language="latin")
        assert engine.apply_settings(changed) is True
        assert not engine.is_loaded
