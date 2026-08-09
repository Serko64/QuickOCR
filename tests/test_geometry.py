"""Multi-Monitor-Koordinaten - der Teil, der bei gemischtem DPI erfahrungsgemaess
als Erstes danebengeht."""

from __future__ import annotations

import pytest

from quickocr.core.geometry import Rect, ScreenInfo, VirtualDesktop


def screen(name, x, y, w, h, dpr):
    return ScreenInfo(
        name=name,
        logical=Rect(x, y, w, h),
        dpr=dpr,
        physical_size=(int(round(w * dpr)), int(round(h * dpr))),
    )


class TestRect:
    def test_from_points_normalisiert_rueckwaerts_gezogene_auswahl(self):
        assert Rect.from_points(300, 200, 100, 50) == Rect(100, 50, 200, 150)

    def test_schnitt_ohne_ueberlappung_ist_leer(self):
        assert Rect(0, 0, 10, 10).intersect(Rect(50, 50, 10, 10)).is_empty


class TestScreenInfo:
    @pytest.mark.parametrize("dpr", [1.0, 1.25, 1.5, 2.0])
    def test_vollflaechige_auswahl_ergibt_ganzen_buffer(self, dpr):
        s = screen("A", 0, 0, 1920, 1080, dpr)
        physical = s.to_physical(s.logical)
        assert (physical.w, physical.h) == s.physical_size
        assert (physical.x, physical.y) == (0, 0)

    def test_retina_verdoppelt_die_koordinaten(self):
        s = screen("A", 0, 0, 1440, 900, 2.0)
        assert s.to_physical(Rect(100, 50, 200, 100)) == Rect(200, 100, 400, 200)

    def test_monitor_links_vom_hauptmonitor(self):
        """Negative Koordinaten muessen relativ zum Monitor aufgeloest werden."""
        s = screen("Links", -1920, 0, 1920, 1080, 1.0)
        assert s.to_physical(Rect(-1920, 0, 100, 100)) == Rect(0, 0, 100, 100)
        assert s.to_physical(Rect(-920, 40, 100, 100)) == Rect(1000, 40, 100, 100)

    def test_auswahl_wird_auf_den_buffer_geklemmt(self):
        s = screen("A", 0, 0, 800, 600, 1.5)
        physical = s.to_physical(Rect(700, 500, 400, 400))
        assert physical.right <= s.physical_size[0]
        assert physical.bottom <= s.physical_size[1]

    def test_krumme_skalierung_nutzt_das_echte_groessenverhaeltnis(self):
        """Bei 125 % rundet Qt die logische Groesse - das Mapping darf das nicht."""
        s = ScreenInfo("A", Rect(0, 0, 1536, 864), 1.25, (1920, 1080))
        physical = s.to_physical(Rect(0, 0, 1536, 864))
        assert (physical.w, physical.h) == (1920, 1080)


class TestVirtualDesktop:
    def test_gesamtausdehnung_ueber_mehrere_monitore(self):
        desktop = VirtualDesktop(
            [screen("A", 0, 0, 1920, 1080, 1.0), screen("B", -1280, -200, 1280, 1024, 1.0)]
        )
        assert desktop.bounds == Rect(-1280, -200, 3200, 1280)

    def test_auswahl_auf_zweitmonitor_trifft_dessen_buffer(self):
        desktop = VirtualDesktop(
            [screen("A", 0, 0, 1920, 1080, 1.0), screen("B", 1920, 0, 1280, 800, 2.0)]
        )
        parts = desktop.split(Rect(2020, 100, 200, 100))
        assert len(parts) == 1
        assert parts[0].screen.name == "B"
        # Lokal (100, 100) auf einem 2x-Display -> (200, 200) im Buffer
        assert parts[0].source == Rect(200, 200, 400, 200)

    def test_auswahl_ueber_monitorgrenze_wird_zerlegt(self):
        desktop = VirtualDesktop(
            [screen("A", 0, 0, 1920, 1080, 1.0), screen("B", 1920, 0, 1280, 800, 1.0)]
        )
        parts = desktop.split(Rect(1820, 100, 200, 50))
        assert {p.screen.name for p in parts} == {"A", "B"}
        # Die Teile duerfen sich im Ergebnisbild weder ueberlappen noch luecken lassen
        parts.sort(key=lambda p: p.dest.x)
        assert parts[0].dest.x == 0
        assert parts[0].dest.right == parts[1].dest.x
        assert sum(p.dest.w for p in parts) == 200

    def test_gemischtes_dpi_nutzt_die_hoechste_aufloesung(self):
        """Der Retina-Anteil darf nicht auf die 1x-Aufloesung heruntergerechnet werden."""
        desktop = VirtualDesktop(
            [screen("A", 0, 0, 1920, 1080, 1.0), screen("B", 1920, 0, 1440, 900, 2.0)]
        )
        selection = Rect(1870, 100, 100, 40)
        assert desktop.output_scale(selection) == 2.0
        assert desktop.output_size(selection) == (200, 80)

        parts = {p.screen.name: p for p in desktop.split(selection)}
        assert parts["A"].source == Rect(1870, 100, 50, 40)  # 1x-Buffer
        assert parts["A"].dest == Rect(0, 0, 100, 80)  # auf 2x gebracht
        assert parts["B"].source == Rect(0, 200, 100, 80)  # 2x-Buffer

    def test_leere_auswahl_liefert_keine_teile(self):
        desktop = VirtualDesktop([screen("A", 0, 0, 1920, 1080, 1.0)])
        assert desktop.split(Rect(0, 0, 0, 0)) == []

    def test_auswahl_ausserhalb_aller_monitore(self):
        desktop = VirtualDesktop([screen("A", 0, 0, 1920, 1080, 1.0)])
        assert desktop.split(Rect(5000, 5000, 100, 100)) == []

    def test_desktop_braucht_mindestens_einen_monitor(self):
        with pytest.raises(ValueError):
            VirtualDesktop([])
