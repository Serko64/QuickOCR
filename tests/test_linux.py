"""Linux-spezifische Teile, die ohne laufenden X-Server testbar sind.

`hotkey.py` selbst (XGrabKey, Event-Loop) braucht eine echte X11-Verbindung
und wird hier bewusst nicht getestet - das ist Sache des manuellen Tests unter
Linux. Getestet wird alles, was reine Abbildung oder Dateisystem-Logik ist.
"""

from __future__ import annotations

import pytest

xlib = pytest.importorskip("Xlib", reason="python-xlib nicht installiert")

from quickocr.platform.base import Hotkey, HotkeyError
from quickocr.platform.linux.keycodes import keysym_for, to_x11
from quickocr.platform.linux.session import is_wayland


class TestKeycodeMapping:
    def test_buchstabe_und_modifier_maske(self):
        from Xlib import X

        mask, name = to_x11(Hotkey.parse("Ctrl+Shift+X"))
        assert mask == X.ControlMask | X.ShiftMask
        assert name == "x"

    def test_cmd_wird_zur_super_taste(self):
        """Linux-Tastaturen kennen kein Cmd - das naheliegende Gegenstueck ist Super/Mod4."""
        from Xlib import X

        mask, _ = to_x11(Hotkey.parse("Cmd+Shift+X"))
        assert mask & X.Mod4Mask

    def test_alt_ist_mod1(self):
        from Xlib import X

        mask, _ = to_x11(Hotkey.parse("Alt+F1"))
        assert mask == X.Mod1Mask

    def test_benannte_tasten_werden_uebersetzt(self):
        _, name = to_x11(Hotkey.parse("Ctrl+Shift+Space"))
        assert name == "space"

    def test_funktionstaste_bleibt_gross(self):
        _, name = to_x11(Hotkey.parse("Ctrl+F12"))
        assert name == "F12"

    def test_unbekannter_modifier_wird_abgelehnt(self):
        with pytest.raises(HotkeyError):
            to_x11(Hotkey(modifiers=frozenset({"Meta2"}), key="X"))

    @pytest.mark.parametrize("name", ["a", "space", "Return", "F1", "F12", "comma"])
    def test_jeder_erzeugte_name_hat_einen_gueltigen_keysym(self, name):
        assert keysym_for(name) != 0

    def test_unbekannter_keysym_wird_abgelehnt(self):
        with pytest.raises(HotkeyError):
            keysym_for("KeineTasteDerWelt")


class TestSessionErkennung:
    def test_wayland_display_gesetzt(self, monkeypatch):
        monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
        monkeypatch.delenv("XDG_SESSION_TYPE", raising=False)
        assert is_wayland() is True

    def test_xdg_session_type_wayland(self, monkeypatch):
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
        assert is_wayland() is True

    def test_x11_sitzung(self, monkeypatch):
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
        assert is_wayland() is False

    def test_ohne_jeden_hinweis_gilt_es_als_x11(self, monkeypatch):
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        monkeypatch.delenv("XDG_SESSION_TYPE", raising=False)
        assert is_wayland() is False


class TestAutostart:
    def test_zunaechst_deaktiviert(self, tmp_path, monkeypatch):
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        from quickocr.platform.linux.autostart import LinuxAutostart

        assert LinuxAutostart().is_enabled() is False

    def test_aktivieren_legt_lesbare_desktop_datei_an(self, tmp_path, monkeypatch):
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        from quickocr.platform.linux.autostart import LinuxAutostart

        autostart = LinuxAutostart()
        autostart.enable()

        assert autostart.is_enabled() is True
        content = (tmp_path / "autostart" / "quickocr.desktop").read_text(encoding="utf-8")
        assert "[Desktop Entry]" in content
        assert "Exec=" in content
        assert "Type=Application" in content

    def test_deaktivieren_entfernt_die_datei(self, tmp_path, monkeypatch):
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        from quickocr.platform.linux.autostart import LinuxAutostart

        autostart = LinuxAutostart()
        autostart.enable()
        autostart.disable()

        assert autostart.is_enabled() is False

    def test_deaktivieren_ohne_vorherige_aktivierung_ist_harmlos(self, tmp_path, monkeypatch):
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        from quickocr.platform.linux.autostart import LinuxAutostart

        LinuxAutostart().disable()  # darf nicht werfen


class TestPermissions:
    def test_x11_gilt_screen_capture_als_erlaubt(self, monkeypatch):
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
        from quickocr.platform.linux.permissions import LinuxPermissions

        assert LinuxPermissions().check_screen_capture() is True

    def test_wayland_meldet_fehlende_screen_capture(self, monkeypatch):
        monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
        from quickocr.platform.linux.permissions import LinuxPermissions

        assert LinuxPermissions().check_screen_capture() is False

    def test_erklaerungen_sind_nie_leer(self):
        from quickocr.platform.linux.permissions import LinuxPermissions

        perms = LinuxPermissions()
        for kind in ("screen_capture", "accessibility", "black_capture", "irgendwas"):
            assert perms.explain(kind).strip()
