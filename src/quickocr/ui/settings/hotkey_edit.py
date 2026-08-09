"""Eingabefeld, das eine Tastenkombination durch Druecken aufnimmt.

Kombinationen abzutippen ist fehleranfaellig; hier drueckt man sie einfach.
Waehrend der Aufnahme werden alle Tasten abgefangen - auch Tab und Enter, die
sonst den Fokus weiterreichen bzw. den Dialog schliessen wuerden.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QWidget

from quickocr.platform.base import Hotkey, HotkeyError

#: Tasten, die ohne Zeichen kommen und einen sprechenden Namen brauchen.
_SPECIAL_KEYS = {
    Qt.Key.Key_Space: "Space",
    Qt.Key.Key_Return: "Return",
    Qt.Key.Key_Enter: "Return",
    Qt.Key.Key_Tab: "Tab",
    Qt.Key.Key_Home: "Home",
    Qt.Key.Key_End: "End",
    Qt.Key.Key_PageUp: "Pageup",
    Qt.Key.Key_PageDown: "Pagedown",
    Qt.Key.Key_Left: "Left",
    Qt.Key.Key_Right: "Right",
    Qt.Key.Key_Up: "Up",
    Qt.Key.Key_Down: "Down",
    Qt.Key.Key_Insert: "Insert",
    Qt.Key.Key_Delete: "Delete",
    Qt.Key.Key_Comma: "Comma",
    Qt.Key.Key_Period: "Period",
    Qt.Key.Key_Minus: "Minus",
    Qt.Key.Key_Plus: "Plus",
}

_MODIFIER_KEYS = {
    Qt.Key.Key_Control,
    Qt.Key.Key_Shift,
    Qt.Key.Key_Alt,
    Qt.Key.Key_Meta,
    Qt.Key.Key_AltGr,
    Qt.Key.Key_CapsLock,
}


class HotkeyEdit(QWidget):
    """Zeigt die aktuelle Kombination und nimmt auf Knopfdruck eine neue auf."""

    hotkey_changed = Signal(str)

    def __init__(self, initial: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value = initial
        self._recording = False

        self._field = QLineEdit(self._pretty(initial))
        self._field.setReadOnly(True)
        self._field.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._field.setMinimumWidth(180)

        self._button = QPushButton("Aendern")
        self._button.setCheckable(True)
        self._button.toggled.connect(self._on_toggled)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._field, 1)
        layout.addWidget(self._button)

    def value(self) -> str:
        return self._value

    def set_value(self, text: str) -> None:
        self._value = text
        self._field.setText(self._pretty(text))

    @staticmethod
    def _pretty(text: str) -> str:
        try:
            return Hotkey.parse(text).display
        except HotkeyError:
            return text

    # ------------------------------------------------------------ Aufnahme

    def _on_toggled(self, checked: bool) -> None:
        self._recording = checked
        if checked:
            self._button.setText("Abbrechen")
            self._field.setText("Tasten druecken ...")
            self.setFocus(Qt.FocusReason.OtherFocusReason)
            self.grabKeyboard()
        else:
            self._button.setText("Aendern")
            self.releaseKeyboard()
            self._field.setText(self._pretty(self._value))

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if not self._recording:
            super().keyPressEvent(event)
            return

        key = Qt.Key(event.key())
        if key == Qt.Key.Key_Escape:
            self._button.setChecked(False)
            return
        if key in _MODIFIER_KEYS:
            return  # auf die Haupttaste warten

        name = self._key_name(key, event.text())
        if name is None:
            return

        modifiers = self._modifier_names(event)
        if not modifiers:
            self._field.setText("Mindestens einen Modifier verwenden")
            return

        candidate = "+".join(modifiers + [name])
        try:
            hotkey = Hotkey.parse(candidate)
        except HotkeyError:
            self._field.setText("Diese Kombination geht nicht")
            return

        self._value = str(hotkey)
        self._button.setChecked(False)
        self.hotkey_changed.emit(self._value)

    @staticmethod
    def _modifier_names(event: QKeyEvent) -> list[str]:
        import sys

        modifiers = event.modifiers()
        names: list[str] = []
        # Qt tauscht auf macOS Control und Meta: ControlModifier ist dort die
        # Cmd-Taste. Ohne diese Sonderbehandlung liefe die Aufnahme falsch.
        if sys.platform == "darwin":
            if modifiers & Qt.KeyboardModifier.ControlModifier:
                names.append("Cmd")
            if modifiers & Qt.KeyboardModifier.MetaModifier:
                names.append("Ctrl")
        else:
            if modifiers & Qt.KeyboardModifier.ControlModifier:
                names.append("Ctrl")
            if modifiers & Qt.KeyboardModifier.MetaModifier:
                names.append("Cmd")
        if modifiers & Qt.KeyboardModifier.AltModifier:
            names.append("Alt")
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            names.append("Shift")
        return names

    @staticmethod
    def _key_name(key: Qt.Key, text: str) -> str | None:
        if key in _SPECIAL_KEYS:
            return _SPECIAL_KEYS[key]
        if Qt.Key.Key_F1 <= key <= Qt.Key.Key_F24:
            return f"F{key - Qt.Key.Key_F1 + 1}"
        if Qt.Key.Key_A <= key <= Qt.Key.Key_Z:
            return chr(key)
        if Qt.Key.Key_0 <= key <= Qt.Key.Key_9:
            return chr(key)
        # Layoutabhaengige Tasten: das gedruckte Zeichen ist die beste Quelle.
        stripped = text.strip()
        if len(stripped) == 1 and stripped.isalnum():
            return stripped.upper()
        return None

    def hideEvent(self, event) -> None:
        # Ein gehaltener Keyboard-Grab wuerde sonst die ganze Anwendung blockieren.
        if self._recording:
            self._button.setChecked(False)
        super().hideEvent(event)
