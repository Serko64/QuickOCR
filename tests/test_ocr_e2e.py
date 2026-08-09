"""End-to-End-Test der echten OCR-Kette.

Laedt beim ersten Lauf das Modell herunter (~15 MB) und braucht dafuer einmalig
eine Internetverbindung. Ueberspringen mit::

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
        pytest.skip(f"OCR-Modell nicht verfuegbar: {exc}")
    return engine


class TestErkennung:
    def test_deutscher_text_wird_erkannt(self, engine, text_image):
        image = text_image(GERMAN_LINES, font_size=16)
        prepared, _ = preprocess(image, "auto")
        result = engine.run(prepared)

        assert not result.is_empty
        text = layout.assemble(result.lines, "newline")
        score = similarity(text, GERMAN_LINES)
        assert score > 0.90, f"Erkennungsrate {score:.2f} zu niedrig:\n{text}"

    def test_umlaute_und_eszett_ueberleben_die_kette(self, engine, text_image):
        image = text_image(["Größe Straße Müller", "ÄÖÜ äöü ß"], font_size=20)
        prepared, _ = preprocess(image, "auto")
        text = layout.normalize(layout.assemble(engine.run(prepared).lines, "newline"))

        assert any(char in text for char in "äöüÄÖÜ"), f"keine Umlaute erkannt: {text!r}"

    def test_winzige_schrift_profitiert_vom_upscaling(self, engine, text_image):
        """Der Fall, fuer den die automatische Aufbereitung gebaut ist.

        Bei 7 px Schriftgroesse liegt das Tintenband unter der Schwelle; die
        Messreihe zeigt dort eine echte Verbesserung (0,957 -> 0,984).
        """
        image = text_image(GERMAN_LINES, font_size=7)

        raw = layout.assemble(engine.run(image).lines, "newline")
        prepared, report = preprocess(image, "auto")
        upscaled = layout.assemble(engine.run(prepared).lines, "newline")

        assert report.scale > 1.0
        assert similarity(upscaled, GERMAN_LINES) >= similarity(raw, GERMAN_LINES)

    def test_normale_schrift_wird_nicht_unnoetig_aufbereitet(self, engine, text_image):
        """Ab etwa 6 px Tintenband liest das Modell ohnehin sauber - dann darf
        die Pipeline keine Rechenzeit fuer Upscaling verbrennen."""
        image = text_image(GERMAN_LINES, font_size=14)
        prepared, report = preprocess(image, "auto")

        assert report.scale == 1.0
        text = layout.assemble(engine.run(prepared).lines, "newline")
        assert similarity(text, GERMAN_LINES) > 0.95

    def test_leere_flaeche_liefert_kein_ergebnis(self, engine):
        import numpy as np

        blank = np.full((120, 400, 3), 255, dtype=np.uint8)
        assert engine.run(blank).is_empty


class TestLaufzeit:
    def test_erkennung_bleibt_interaktiv(self, engine, text_image):
        image = text_image(GERMAN_LINES, font_size=16)
        prepared, _ = preprocess(image, "auto")

        engine.run(prepared)  # Warmlauf
        result = engine.run(prepared)

        assert result.duration_ms < 5000, f"OCR dauerte {result.duration_ms} ms"

    def test_modell_wird_nur_einmal_geladen(self, engine, text_image):
        assert engine.is_loaded
        before = engine._ocr
        engine.run(text_image(["Test"], font_size=20))
        assert engine._ocr is before


class TestCache:
    def test_geladenes_modell_gilt_als_zwischengespeichert(self, engine):
        assert engine.is_cached()

    def test_modellwechsel_erzwingt_neuladen(self, engine):
        changed = Settings(model_tier="fast", language="latin")
        assert engine.apply_settings(changed) is True
        assert not engine.is_loaded
