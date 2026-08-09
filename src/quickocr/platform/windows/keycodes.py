"""Abbildung unserer Hotkey-Notation auf Win32 Virtual-Key-Codes."""

from __future__ import annotations

from quickocr.platform.base import Hotkey, HotkeyError

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
#: Verhindert, dass ein gehaltener Hotkey eine Flut von Aufnahmen ausloest.
MOD_NOREPEAT = 0x4000

_MODIFIER_FLAGS = {
    "Ctrl": MOD_CONTROL,
    "Alt": MOD_ALT,
    "Shift": MOD_SHIFT,
    # Auf Windows gibt es kein Cmd - die Taste heisst Windows-Taste.
    "Cmd": MOD_WIN,
}

_NAMED_KEYS = {
    "Space": 0x20,
    "Enter": 0x0D,
    "Return": 0x0D,
    "Tab": 0x09,
    "Escape": 0x1B,
    "Esc": 0x1B,
    "Backspace": 0x08,
    "Delete": 0x2E,
    "Insert": 0x2D,
    "Home": 0x24,
    "End": 0x23,
    "Pageup": 0x21,
    "Pagedown": 0x22,
    "Left": 0x25,
    "Up": 0x26,
    "Right": 0x27,
    "Down": 0x28,
    "Print": 0x2C,
    "Printscreen": 0x2C,
    "Plus": 0xBB,
    "Minus": 0xBD,
    "Comma": 0xBC,
    "Period": 0xBE,
}


def to_win32(hotkey: Hotkey) -> tuple[int, int]:
    """(modifiers, virtual key code) fuer RegisterHotKey."""
    flags = MOD_NOREPEAT
    for modifier in hotkey.modifiers:
        flag = _MODIFIER_FLAGS.get(modifier)
        if flag is None:
            raise HotkeyError(f"Modifier {modifier!r} gibt es unter Windows nicht")
        flags |= flag

    key = hotkey.key
    if len(key) == 1 and (key.isalpha() or key.isdigit()):
        return flags, ord(key.upper())

    normalized = key.capitalize()
    if normalized in _NAMED_KEYS:
        return flags, _NAMED_KEYS[normalized]

    if normalized.startswith("F") and normalized[1:].isdigit():
        number = int(normalized[1:])
        if 1 <= number <= 24:
            return flags, 0x70 + number - 1

    raise HotkeyError(f"Taste {key!r} wird unter Windows nicht unterstuetzt")
