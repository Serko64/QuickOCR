"""Abbildung unserer Hotkey-Notation auf X11-Keysyms und Modifier-Masken.

Anders als bei Windows und macOS gibt es hier keine feste Tabelle: X11 kennt
fuer praktisch jede Taste einen benannten Keysym (``Xlib.XK``), den
``string_to_keysym`` direkt aufloest. Nur die wenigen Namen, bei denen unsere
eigene Notation von X11s Schreibweise abweicht, werden uebersetzt.
"""

from __future__ import annotations

from quickocr.platform.base import Hotkey, HotkeyError

_KEY_ALIASES = {
    "Space": "space",
    "Enter": "Return",
    "Return": "Return",
    "Tab": "Tab",
    "Escape": "Escape",
    "Esc": "Escape",
    "Backspace": "BackSpace",
    "Delete": "Delete",
    "Insert": "Insert",
    "Home": "Home",
    "End": "End",
    "Pageup": "Prior",
    "Pagedown": "Next",
    "Left": "Left",
    "Right": "Right",
    "Up": "Up",
    "Down": "Down",
    "Comma": "comma",
    "Period": "period",
    "Minus": "minus",
    "Plus": "plus",
    "Print": "Print",
    "Printscreen": "Print",
}


def to_x11(hotkey: Hotkey) -> tuple[int, str]:
    """(Modifier-Maske, Keysym-Name) - die Maske wird von `hotkey.py` in einen
    echten Keycode aufgeloest, weil das eine offene X11-Verbindung braucht."""
    from Xlib import X

    modifier_flags = {
        "Ctrl": X.ControlMask,
        "Alt": X.Mod1Mask,
        "Shift": X.ShiftMask,
        # Linux-Tastaturen kennen kein "Cmd" - die Windows-/Super-Taste ist
        # das naheliegende Gegenstueck und unter X11 ueblicherweise Mod4Mask.
        "Cmd": X.Mod4Mask,
    }

    mask = 0
    for modifier in hotkey.modifiers:
        flag = modifier_flags.get(modifier)
        if flag is None:
            raise HotkeyError(f"Modifier {modifier!r} gibt es unter Linux nicht")
        mask |= flag

    key = hotkey.key
    name = _KEY_ALIASES.get(key)
    if name is None:
        if len(key) == 1:
            name = key.lower() if key.isalpha() else key
        elif key.upper().startswith("F") and key[1:].isdigit():
            name = key.upper()
        else:
            name = key

    return mask, name


def keysym_for(name: str) -> int:
    from Xlib import XK

    keysym = XK.string_to_keysym(name)
    if keysym == 0:
        raise HotkeyError(f"X11 kennt keinen Keysym namens {name!r}")
    return keysym
