from __future__ import annotations

import pytest

from quickocr.platform.base import Hotkey, HotkeyError


class TestParsing:
    def test_simple_combination(self):
        hotkey = Hotkey.parse("Ctrl+Shift+X")
        assert hotkey.key == "X"
        assert hotkey.modifiers == frozenset({"Ctrl", "Shift"})

    @pytest.mark.parametrize(
        "text",
        ["ctrl+shift+x", "CTRL+SHIFT+X", "Control+Shift+x", "Ctrl-Shift-X", " Ctrl + Shift + X "],
    )
    def test_casing_does_not_matter(self, text):
        assert str(Hotkey.parse(text)) == "Ctrl+Shift+X"

    def test_modifier_order_is_normalized(self):
        assert str(Hotkey.parse("Shift+Ctrl+X")) == str(Hotkey.parse("Ctrl+Shift+X"))

    @pytest.mark.parametrize(
        "alias,expected", [("Cmd", "Cmd"), ("Command", "Cmd"), ("Meta", "Cmd"), ("Option", "Alt")]
    )
    def test_platform_aliases(self, alias, expected):
        assert expected in Hotkey.parse(f"{alias}+Shift+X").modifiers

    def test_function_keys(self):
        assert Hotkey.parse("Ctrl+F12").key == "F12"

    def test_named_keys(self):
        assert Hotkey.parse("Ctrl+Shift+Space").key == "Space"


class TestErrors:
    @pytest.mark.parametrize("text", ["", "   ", "+++"])
    def test_empty_input(self, text):
        with pytest.raises(HotkeyError):
            Hotkey.parse(text)

    def test_without_modifier_is_rejected(self):
        """Without a modifier, the key would be intercepted system-wide."""
        with pytest.raises(HotkeyError):
            Hotkey.parse("X")

    def test_without_main_key_is_rejected(self):
        with pytest.raises(HotkeyError):
            Hotkey.parse("Ctrl+Shift")

    def test_two_main_keys_are_rejected(self):
        with pytest.raises(HotkeyError):
            Hotkey.parse("Ctrl+X+Y")


class TestWindowsMapping:
    def test_letter_becomes_a_virtual_key(self):
        from quickocr.platform.windows.keycodes import MOD_CONTROL, MOD_SHIFT, to_win32

        modifiers, vk = to_win32(Hotkey.parse("Ctrl+Shift+X"))
        assert vk == ord("X")
        assert modifiers & MOD_CONTROL and modifiers & MOD_SHIFT

    def test_norepeat_is_always_set(self):
        """Otherwise a held-down hotkey fires a flood of captures."""
        from quickocr.platform.windows.keycodes import MOD_NOREPEAT, to_win32

        modifiers, _ = to_win32(Hotkey.parse("Ctrl+Shift+X"))
        assert modifiers & MOD_NOREPEAT

    def test_function_key(self):
        from quickocr.platform.windows.keycodes import to_win32

        assert to_win32(Hotkey.parse("Ctrl+F1"))[1] == 0x70

    def test_unknown_key_is_rejected(self):
        from quickocr.platform.windows.keycodes import to_win32

        with pytest.raises(HotkeyError):
            to_win32(Hotkey(modifiers=frozenset({"Ctrl"}), key="MoonKey"))


class TestMacMapping:
    def test_carbon_keycode_and_modifier(self):
        from quickocr.platform.macos.keycodes import CMD_KEY, SHIFT_KEY, to_carbon

        modifiers, keycode = to_carbon(Hotkey.parse("Cmd+Shift+X"))
        assert keycode == 0x07  # ANSI position of X
        assert modifiers == CMD_KEY | SHIFT_KEY

    def test_unknown_key_is_rejected(self):
        from quickocr.platform.macos.keycodes import to_carbon

        with pytest.raises(HotkeyError):
            to_carbon(Hotkey(modifiers=frozenset({"Cmd"}), key="MoonKey"))
