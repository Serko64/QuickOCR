from __future__ import annotations

import numpy as np
import pytest

from quickocr.core.preprocessing.pipeline import (
    MAX_UPSCALE,
    UPSCALE_INK_THRESHOLD,
    estimate_text_height,
    preprocess,
)


class TestAutoEntscheidung:
    def test_winzige_schrift_wird_hochskaliert(self, text_image):
        image = text_image(["Größe: 12,5 m²", "Müller & Söhne"], font_size=7)
        result, report = preprocess(image, "auto")

        assert report.scale == MAX_UPSCALE, f"kein Upscale bei winziger Schrift: {report.summary}"
        assert result.shape[0] > image.shape[0]

    def test_normale_schrift_bleibt_unveraendert(self, text_image):
        """Ab etwa 6 px Tintenband liest das Modell ohnehin fehlerfrei -
        Upscaling waere dort reine Rechenzeit."""
        image = text_image(["Größe: 12,5 m²", "Müller & Söhne"], font_size=14)
        result, report = preprocess(image, "auto")

        assert report.scale == 1.0
        assert result.shape[:2] == image.shape[:2]

    def test_grosse_schrift_bleibt_unveraendert(self, text_image):
        image = text_image(["Größe: 12,5 m²", "Müller & Söhne"], font_size=40)
        result, report = preprocess(image, "auto")

        assert report.scale == 1.0
        assert result.shape[:2] == image.shape[:2]

    def test_es_wird_nie_staerker_als_zweifach_skaliert(self, text_image):
        """Dreifach hat in der Messreihe durchgehend geschadet."""
        image = text_image(["winzig"], font_size=6)
        _, report = preprocess(image, "auto")
        assert report.scale <= 2.0

    def test_winziger_ausschnitt_ohne_messbare_zeilen_wird_trotzdem_vergroessert(self):
        tiny = np.full((20, 60, 3), 255, dtype=np.uint8)
        _, report = preprocess(tiny, "auto")
        assert report.scale > 1.0

    def test_modus_off_reicht_das_bild_unveraendert_durch(self, text_image):
        image = text_image(["Test"], font_size=8)
        result, report = preprocess(image, "off")

        assert result is image
        assert report.steps == []

    def test_modus_force_wendet_alle_schritte_an(self, text_image):
        image = text_image(["Test"], font_size=40)
        _, report = preprocess(image, "force")

        assert "Kontrast (CLAHE)" in report.steps
        assert any(step.startswith("Unsharp") for step in report.steps)


class TestGrenzfaelle:
    def test_leeres_bild_stuerzt_nicht_ab(self):
        empty = np.zeros((0, 0, 3), dtype=np.uint8)
        result, report = preprocess(empty, "auto")
        assert result.size == 0 and report.steps == []

    def test_none_wird_toleriert(self):
        result, _ = preprocess(None, "auto")
        assert result is None

    def test_alphakanal_wird_entfernt(self):
        rgba = np.full((80, 200, 4), 255, dtype=np.uint8)
        result, report = preprocess(rgba, "auto")
        assert result.shape[2] == 3
        assert "Alpha entfernt" in report.steps

    def test_ergebnis_ist_immer_dreikanalig(self, text_image):
        image = text_image(["Test"], font_size=20)
        result, _ = preprocess(image, "auto")
        assert result.ndim == 3 and result.shape[2] == 3

    def test_upscale_sprengt_nicht_den_speicher(self):
        """Ein grosser, kontrastarmer Ausschnitt darf nicht ins Unendliche wachsen."""
        large = np.full((1400, 2400, 3), 250, dtype=np.uint8)
        result, _ = preprocess(large, "auto")
        assert result.shape[0] * result.shape[1] <= 4_000_000 * 1.05

    def test_pipeline_bleibt_schnell(self, text_image):
        image = text_image(["Ein typischer Ausschnitt mit Text"], font_size=14)
        _, report = preprocess(image, "auto")
        assert report.duration_ms < 200


class TestZeilenhoehenschaetzung:
    @pytest.mark.parametrize("font_size", [10, 16, 28])
    def test_schaetzung_waechst_mit_der_schriftgroesse(self, text_image, font_size):
        import cv2

        image = text_image(["Hamburgefonstiv"] * 3, font_size=font_size)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        assert estimate_text_height(gray) > 0

    def test_leere_flaeche_liefert_null(self):
        assert estimate_text_height(np.full((100, 100), 255, dtype=np.uint8)) == 0.0

    def test_schaetzung_trennt_winzige_von_normaler_schrift(self, text_image):
        """Die eine Unterscheidung, auf die es fuer die Auto-Entscheidung ankommt."""
        import cv2

        def ink(font_size):
            image = text_image(["Hamburgefonstiv"] * 3, font_size=font_size)
            return estimate_text_height(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))

        assert ink(7) < UPSCALE_INK_THRESHOLD
        assert ink(16) >= UPSCALE_INK_THRESHOLD
        assert ink(44) > ink(16) > ink(7)
