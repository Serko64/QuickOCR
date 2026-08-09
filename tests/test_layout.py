from __future__ import annotations

from quickocr.core.ocr.engine import TextLine
from quickocr.core.ocr.layout import assemble, normalize


def line(text, top, left=0, height=20):
    box = [(left, top), (left + 100, top), (left + 100, top + height), (left, top + height)]
    return TextLine(text=text, confidence=0.99, box=box)


class TestLesereihenfolge:
    def test_zeilen_werden_nach_position_sortiert(self):
        lines = [line("Dritte", 200), line("Erste", 0), line("Zweite", 100)]
        assert assemble(lines, "newline") == "Erste\nZweite\nDritte"

    def test_fragmente_derselben_zeile_werden_von_links_nach_rechts_verbunden(self):
        lines = [line("Welt", 0, left=200), line("Hallo", 0, left=0)]
        assert assemble(lines, "newline") == "Hallo Welt"

    def test_zeilen_ohne_koordinaten_gehen_nicht_verloren(self):
        lines = [line("Mit Box", 0), TextLine(text="Ohne Box", confidence=0.5)]
        assert "Ohne Box" in assemble(lines, "newline")


class TestModi:
    def test_space_ergibt_einen_absatz(self):
        lines = [line("Erste", 0), line("Zweite", 100)]
        assert assemble(lines, "space") == "Erste Zweite"

    def test_newline_behaelt_jede_zeile(self):
        lines = [line("Erste", 0), line("Zweite", 100)]
        assert assemble(lines, "newline") == "Erste\nZweite"


class TestSmartJoin:
    def test_umbruch_mitten_im_satz_wird_zusammengezogen(self):
        lines = [line("Dies ist ein langer", 0), line("umgebrochener Satz.", 100)]
        assert assemble(lines, "smart") == "Dies ist ein langer umgebrochener Satz."

    def test_satzende_behaelt_den_umbruch(self):
        lines = [line("Erster Satz.", 0), line("Zweiter Satz.", 100)]
        assert assemble(lines, "smart") == "Erster Satz.\nZweiter Satz."

    def test_grossbuchstabe_beginnt_eine_neue_zeile(self):
        lines = [line("Überschrift", 0), line("Absatz beginnt", 100)]
        assert "\n" in assemble(lines, "smart")

    def test_silbentrennung_wird_aufgeloest(self):
        lines = [line("Bei-", 0), line("spiel", 100)]
        assert assemble(lines, "smart") == "Beispiel"

    def test_zahl_am_zeilenanfang_gilt_als_fortsetzung(self):
        lines = [line("Der Betrag lautet", 0), line("12,50 Euro.", 100)]
        assert assemble(lines, "smart") == "Der Betrag lautet 12,50 Euro."


class TestNormalize:
    def test_sonderzeichen_und_umlaute_bleiben_erhalten(self):
        text = "Größe: 12,5 m² — Straße · ÄÖÜ ß"
        assert normalize(text) == text

    def test_windows_zeilenenden_werden_vereinheitlicht(self):
        assert normalize("a\r\nb\rc") == "a\nb\nc"

    def test_leerzeichen_am_zeilenende_verschwinden(self):
        assert normalize("Zeile   \nZweite  ") == "Zeile\nZweite"

    def test_mehrfache_leerzeilen_werden_zusammengefasst(self):
        assert normalize("a\n\n\n\nb") == "a\n\nb"

    def test_leerer_text(self):
        assert normalize("   \n\n  ") == ""
