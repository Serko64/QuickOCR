from __future__ import annotations

from quickocr.core.ocr.engine import TextLine
from quickocr.core.ocr.layout import assemble, normalize


def line(text, top, left=0, height=20):
    box = [(left, top), (left + 100, top), (left + 100, top + height), (left, top + height)]
    return TextLine(text=text, confidence=0.99, box=box)


class TestReadingOrder:
    def test_lines_are_sorted_by_position(self):
        lines = [line("Third", 200), line("First", 0), line("Second", 100)]
        assert assemble(lines, "newline") == "First\nSecond\nThird"

    def test_fragments_of_the_same_line_are_joined_left_to_right(self):
        lines = [line("World", 0, left=200), line("Hello", 0, left=0)]
        assert assemble(lines, "newline") == "Hello World"

    def test_lines_without_coordinates_are_not_lost(self):
        lines = [line("With box", 0), TextLine(text="Without box", confidence=0.5)]
        assert "Without box" in assemble(lines, "newline")


class TestModes:
    def test_space_yields_one_paragraph(self):
        lines = [line("First", 0), line("Second", 100)]
        assert assemble(lines, "space") == "First Second"

    def test_newline_keeps_every_line(self):
        lines = [line("First", 0), line("Second", 100)]
        assert assemble(lines, "newline") == "First\nSecond"


class TestSmartJoin:
    def test_wrap_mid_sentence_is_joined(self):
        lines = [line("This is a long", 0), line("wrapped sentence.", 100)]
        assert assemble(lines, "smart") == "This is a long wrapped sentence."

    def test_end_of_sentence_keeps_the_break(self):
        lines = [line("First sentence.", 0), line("Second sentence.", 100)]
        assert assemble(lines, "smart") == "First sentence.\nSecond sentence."

    def test_capital_letter_starts_a_new_line(self):
        lines = [line("Heading", 0), line("Paragraph starts", 100)]
        assert "\n" in assemble(lines, "smart")

    def test_hyphenation_is_resolved(self):
        lines = [line("exam-", 0), line("ple", 100)]
        assert assemble(lines, "smart") == "example"

    def test_number_at_line_start_counts_as_a_continuation(self):
        lines = [line("The amount is", 0), line("12.50 dollars.", 100)]
        assert assemble(lines, "smart") == "The amount is 12.50 dollars."


class TestNormalize:
    def test_special_characters_and_umlauts_are_preserved(self):
        text = "Größe: 12,5 m² — Straße · ÄÖÜ ß"
        assert normalize(text) == text

    def test_windows_line_endings_are_unified(self):
        assert normalize("a\r\nb\rc") == "a\nb\nc"

    def test_trailing_whitespace_is_removed(self):
        assert normalize("Line   \nSecond  ") == "Line\nSecond"

    def test_multiple_blank_lines_are_collapsed(self):
        assert normalize("a\n\n\n\nb") == "a\n\nb"

    def test_empty_text(self):
        assert normalize("   \n\n  ") == ""
