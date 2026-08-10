"""Mapping our hotkey notation onto X11 keysyms and modifier masks.

Unlike Windows and macOS, there's no fixed table here: X11 has a named keysym
(``Xlib.XK``) for practically every key, which ``string_to_keysym`` resolves
directly. Only the handful of names where our own notation differs from
X11's spelling get translated.
"""

from __future__ import annotations

from PySide6.QtCore import QCoreApplication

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
    """(modifier mask, keysym name) - `hotkey.py` resolves the mask into an
    actual key code, since that needs an open X11 connection."""
    from Xlib import X

    modifier_flags = {
        "Ctrl": X.ControlMask,
        "Alt": X.Mod1Mask,
        "Shift": X.ShiftMask,
        # Linux keyboards have no "Cmd" - the Windows/Super key is the
        # closest equivalent and is usually Mod4Mask under X11.
        "Cmd": X.Mod4Mask,
    }

    mask = 0
    for modifier in hotkey.modifiers:
        flag = modifier_flags.get(modifier)
        if flag is None:
            raise HotkeyError(
                QCoreApplication.translate("Hotkey", "Modifier {0!r} gibt es unter Linux nicht").format(
                    modifier
                )
            )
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
        raise HotkeyError(
            QCoreApplication.translate("Hotkey", "X11 kennt keinen Keysym namens {0!r}").format(name)
        )
    return keysym
