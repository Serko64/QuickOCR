"""Zusammensetzen des Ausschnitts aus den Monitor-Buffern.

Hier faellt auf, wenn Overlay-Koordinaten und aufgenommene Pixel auseinander
laufen - der Fehler, der sich in der App als "Auswahl trifft daneben" zeigt.
"""

from __future__ import annotations

import numpy as np
import pytest

from quickocr.app import compose_selection, looks_black
from quickocr.core.geometry import Rect, ScreenInfo
from quickocr.platform.base import CapturedScreen


def capture(name, x, y, w, h, dpr, fill=None):
    physical = (int(w * dpr), int(h * dpr))
    image = np.zeros((physical[1], physical[0], 3), dtype=np.uint8)
    if fill is not None:
        image[:, :] = fill
    screen = ScreenInfo(name=name, logical=Rect(x, y, w, h), dpr=dpr, physical_size=physical)
    return CapturedScreen(screen=screen, image=image)


class TestEinzelnerMonitor:
    def test_ausschnitt_hat_die_erwartete_groesse(self):
        shot = capture("A", 0, 0, 1920, 1080, 1.0)
        result = compose_selection([shot], Rect(100, 50, 300, 200))
        assert result.shape[:2] == (200, 300)

    def test_retina_liefert_die_doppelte_pixelzahl(self):
        """Auf einem 2x-Display muessen 300x200 Punkte 600x400 Pixel ergeben."""
        shot = capture("A", 0, 0, 1440, 900, 2.0)
        result = compose_selection([shot], Rect(100, 50, 300, 200))
        assert result.shape[:2] == (400, 600)

    def test_ausschnitt_stammt_von_der_richtigen_stelle(self):
        shot = capture("A", 0, 0, 800, 600, 1.0)
        shot.image[100:150, 200:300] = 255  # Markierung im Buffer

        result = compose_selection([shot], Rect(200, 100, 100, 50))
        assert result.min() == 255, "Ausschnitt liegt nicht auf der Markierung"

    def test_monitor_mit_negativem_ursprung(self):
        shot = capture("Links", -1920, 0, 1920, 1080, 1.0)
        shot.image[0:100, 0:100] = 255

        result = compose_selection([shot], Rect(-1920, 0, 100, 100))
        assert result.shape[:2] == (100, 100)
        assert result.min() == 255


class TestMehrereMonitore:
    def test_auswahl_landet_auf_dem_richtigen_monitor(self):
        left = capture("A", 0, 0, 1920, 1080, 1.0, fill=10)
        right = capture("B", 1920, 0, 1280, 800, 1.0, fill=200)

        result = compose_selection([left, right], Rect(2000, 100, 100, 100))
        assert int(result.mean()) == 200

    def test_auswahl_ueber_die_grenze_wird_zusammengesetzt(self):
        left = capture("A", 0, 0, 1920, 1080, 1.0, fill=10)
        right = capture("B", 1920, 0, 1280, 800, 1.0, fill=200)

        result = compose_selection([left, right], Rect(1820, 100, 200, 100))
        assert result.shape[:2] == (100, 200)
        # Linke Haelfte vom linken, rechte vom rechten Monitor
        assert int(result[:, :100].mean()) == 10
        assert int(result[:, 100:].mean()) == 200

    def test_gemischtes_dpi_ergibt_ein_lueckenloses_bild(self):
        """Retina + Nicht-Retina: das Ergebnis darf keine schwarzen Streifen haben."""
        left = capture("A", 0, 0, 1920, 1080, 1.0, fill=10)
        right = capture("B", 1920, 0, 1440, 900, 2.0, fill=200)

        result = compose_selection([left, right], Rect(1870, 100, 100, 40))
        assert result.shape[:2] == (80, 200)  # auf 2x normalisiert
        assert result.min() > 0, "unbefuellte Pixel im zusammengesetzten Bild"


class TestGrenzfaelle:
    def test_ohne_aufnahme_kein_ergebnis(self):
        assert compose_selection([], Rect(0, 0, 100, 100)) is None

    def test_auswahl_ausserhalb_aller_monitore(self):
        shot = capture("A", 0, 0, 1920, 1080, 1.0)
        assert compose_selection([shot], Rect(5000, 5000, 100, 100)) is None

    def test_leere_auswahl(self):
        shot = capture("A", 0, 0, 1920, 1080, 1.0)
        assert compose_selection([shot], Rect(10, 10, 0, 0)) is None


class TestSchwarzerkennung:
    def test_schwarzes_bild_wird_erkannt(self):
        assert looks_black(np.zeros((100, 100, 3), dtype=np.uint8))

    def test_fast_schwarzes_bild_wird_erkannt(self):
        assert looks_black(np.full((100, 100, 3), 5, dtype=np.uint8))

    def test_normales_bild_wird_nicht_faelschlich_gemeldet(self):
        image = np.zeros((100, 100, 3), dtype=np.uint8)
        image[0, 0] = 200  # ein einziger heller Pixel reicht
        assert not looks_black(image)

    @pytest.mark.parametrize("image", [None, np.zeros((0, 0, 3), dtype=np.uint8)])
    def test_kein_bild_gilt_nicht_als_schwarz(self, image):
        assert not looks_black(image)
