"""Linux-specific parts that are testable without a running X server.

`hotkey.py` itself (XGrabKey, event loop) needs a real X11 connection and is
deliberately not tested here - that's covered by manual testing on Linux.
Everything that's pure mapping or filesystem logic is tested here.
"""

from __future__ import annotations

import pytest

xlib = pytest.importorskip("Xlib", reason="python-xlib not installed")

from quickocr.platform.base import Hotkey, HotkeyError
from quickocr.platform.linux.keycodes import keysym_for, to_x11
from quickocr.platform.linux.session import is_wayland


class TestKeycodeMapping:
    def test_letter_and_modifier_mask(self):
        from Xlib import X

        mask, name = to_x11(Hotkey.parse("Ctrl+Shift+X"))
        assert mask == X.ControlMask | X.ShiftMask
        assert name == "x"

    def test_cmd_becomes_the_super_key(self):
        """Linux keyboards have no Cmd - the closest equivalent is Super/Mod4."""
        from Xlib import X

        mask, _ = to_x11(Hotkey.parse("Cmd+Shift+X"))
        assert mask & X.Mod4Mask

    def test_alt_is_mod1(self):
        from Xlib import X

        mask, _ = to_x11(Hotkey.parse("Alt+F1"))
        assert mask == X.Mod1Mask

    def test_named_keys_are_translated(self):
        _, name = to_x11(Hotkey.parse("Ctrl+Shift+Space"))
        assert name == "space"

    def test_function_key_stays_uppercase(self):
        _, name = to_x11(Hotkey.parse("Ctrl+F12"))
        assert name == "F12"

    def test_unknown_modifier_is_rejected(self):
        with pytest.raises(HotkeyError):
            to_x11(Hotkey(modifiers=frozenset({"Meta2"}), key="X"))

    @pytest.mark.parametrize("name", ["a", "space", "Return", "F1", "F12", "comma"])
    def test_every_generated_name_has_a_valid_keysym(self, name):
        assert keysym_for(name) != 0

    def test_unknown_keysym_is_rejected(self):
        with pytest.raises(HotkeyError):
            keysym_for("NoSuchKeyInTheWorld")


class TestSessionDetection:
    def test_wayland_display_set(self, monkeypatch):
        monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
        monkeypatch.delenv("XDG_SESSION_TYPE", raising=False)
        assert is_wayland() is True

    def test_xdg_session_type_wayland(self, monkeypatch):
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
        assert is_wayland() is True

    def test_x11_session(self, monkeypatch):
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
        assert is_wayland() is False

    def test_without_any_hint_it_counts_as_x11(self, monkeypatch):
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        monkeypatch.delenv("XDG_SESSION_TYPE", raising=False)
        assert is_wayland() is False


class TestAutostart:
    def test_initially_disabled(self, tmp_path, monkeypatch):
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        from quickocr.platform.linux.autostart import LinuxAutostart

        assert LinuxAutostart().is_enabled() is False

    def test_enabling_creates_a_readable_desktop_file(self, tmp_path, monkeypatch):
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        from quickocr.platform.linux.autostart import LinuxAutostart

        autostart = LinuxAutostart()
        autostart.enable()

        assert autostart.is_enabled() is True
        content = (tmp_path / "autostart" / "quickocr.desktop").read_text(encoding="utf-8")
        assert "[Desktop Entry]" in content
        assert "Exec=" in content
        assert "Type=Application" in content

    def test_disabling_removes_the_file(self, tmp_path, monkeypatch):
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        from quickocr.platform.linux.autostart import LinuxAutostart

        autostart = LinuxAutostart()
        autostart.enable()
        autostart.disable()

        assert autostart.is_enabled() is False

    def test_disabling_without_prior_enabling_is_harmless(self, tmp_path, monkeypatch):
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        from quickocr.platform.linux.autostart import LinuxAutostart

        LinuxAutostart().disable()  # must not raise


class TestPermissions:
    def test_x11_counts_screen_capture_as_allowed(self, monkeypatch):
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
        from quickocr.platform.linux.permissions import LinuxPermissions

        assert LinuxPermissions().check_screen_capture() is True

    def test_wayland_reports_missing_screen_capture(self, monkeypatch):
        monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
        from quickocr.platform.linux.permissions import LinuxPermissions

        assert LinuxPermissions().check_screen_capture() is False

    def test_explanations_are_never_empty(self):
        from quickocr.platform.linux.permissions import LinuxPermissions

        perms = LinuxPermissions()
        for kind in ("screen_capture", "accessibility", "black_capture", "something_else"):
            assert perms.explain(kind).strip()
