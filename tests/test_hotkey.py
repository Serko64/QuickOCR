from __future__ import annotations

import pytest

from quickocr.platform.base import Hotkey, HotkeyError


class TestParsing:
    def test_einfache_kombination(self):
        hotkey = Hotkey.parse("Ctrl+Shift+X")
        assert hotkey.key == "X"
        assert hotkey.modifiers == frozenset({"Ctrl", "Shift"})

    @pytest.mark.parametrize(
        "text",
        ["ctrl+shift+x", "CTRL+SHIFT+X", "Control+Shift+x", "Ctrl-Shift-X", " Ctrl + Shift + X "],
    )
    def test_schreibweise_ist_egal(self, text):
        assert str(Hotkey.parse(text)) == "Ctrl+Shift+X"

    def test_modifier_reihenfolge_wird_normalisiert(self):
        assert str(Hotkey.parse("Shift+Ctrl+X")) == str(Hotkey.parse("Ctrl+Shift+X"))

    @pytest.mark.parametrize(
        "alias,expected", [("Cmd", "Cmd"), ("Command", "Cmd"), ("Meta", "Cmd"), ("Option", "Alt")]
    )
    def test_plattform_aliasse(self, alias, expected):
        assert expected in Hotkey.parse(f"{alias}+Shift+X").modifiers

    def test_funktionstasten(self):
        assert Hotkey.parse("Ctrl+F12").key == "F12"

    def test_benannte_tasten(self):
        assert Hotkey.parse("Ctrl+Shift+Space").key == "Space"


class TestFehler:
    @pytest.mark.parametrize("text", ["", "   ", "+++"])
    def test_leere_eingabe(self, text):
        with pytest.raises(HotkeyError):
            Hotkey.parse(text)

    def test_ohne_modifier_wird_abgelehnt(self):
        """Ohne Modifier wuerde die Taste systemweit abgefangen."""
        with pytest.raises(HotkeyError):
            Hotkey.parse("X")

    def test_ohne_haupttaste_wird_abgelehnt(self):
        with pytest.raises(HotkeyError):
            Hotkey.parse("Ctrl+Shift")

    def test_zwei_haupttasten_werden_abgelehnt(self):
        with pytest.raises(HotkeyError):
            Hotkey.parse("Ctrl+X+Y")


class TestWindowsMapping:
    def test_buchstabe_wird_zum_virtual_key(self):
        from quickocr.platform.windows.keycodes import MOD_CONTROL, MOD_SHIFT, to_win32

        modifiers, vk = to_win32(Hotkey.parse("Ctrl+Shift+X"))
        assert vk == ord("X")
        assert modifiers & MOD_CONTROL and modifiers & MOD_SHIFT

    def test_norepeat_ist_immer_gesetzt(self):
        """Sonst loest ein gehaltener Hotkey eine Flut von Aufnahmen aus."""
        from quickocr.platform.windows.keycodes import MOD_NOREPEAT, to_win32

        modifiers, _ = to_win32(Hotkey.parse("Ctrl+Shift+X"))
        assert modifiers & MOD_NOREPEAT

    def test_funktionstaste(self):
        from quickocr.platform.windows.keycodes import to_win32

        assert to_win32(Hotkey.parse("Ctrl+F1"))[1] == 0x70

    def test_unbekannte_taste_wird_abgelehnt(self):
        from quickocr.platform.windows.keycodes import to_win32

        with pytest.raises(HotkeyError):
            to_win32(Hotkey(modifiers=frozenset({"Ctrl"}), key="Mondtaste"))


class TestMacMapping:
    def test_carbon_keycode_und_modifier(self):
        from quickocr.platform.macos.keycodes import CMD_KEY, SHIFT_KEY, to_carbon

        modifiers, keycode = to_carbon(Hotkey.parse("Cmd+Shift+X"))
        assert keycode == 0x07  # ANSI-Position von X
        assert modifiers == CMD_KEY | SHIFT_KEY

    def test_unbekannte_taste_wird_abgelehnt(self):
        from quickocr.platform.macos.keycodes import to_carbon

        with pytest.raises(HotkeyError):
            to_carbon(Hotkey(modifiers=frozenset({"Cmd"}), key="Mondtaste"))
