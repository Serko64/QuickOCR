"""Persistent settings as JSON in the user config directory.

Deliberately not using QSettings: the file should live in the same place and
format on every platform, and be hand-editable.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import tempfile
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

from platformdirs import user_cache_dir, user_config_dir, user_log_dir

from quickocr import APP_NAME

log = logging.getLogger(__name__)

DEFAULT_HOTKEY_WINDOWS = "Ctrl+Shift+X"
DEFAULT_HOTKEY_MACOS = "Cmd+Shift+X"


def default_hotkey() -> str:
    return DEFAULT_HOTKEY_MACOS if sys.platform == "darwin" else DEFAULT_HOTKEY_WINDOWS


def config_dir() -> Path:
    return Path(user_config_dir(APP_NAME, appauthor=False))


def cache_dir() -> Path:
    return Path(user_cache_dir(APP_NAME, appauthor=False))


def models_dir() -> Path:
    return cache_dir() / "models"


def log_dir() -> Path:
    return Path(user_log_dir(APP_NAME, appauthor=False))


def config_path() -> Path:
    return config_dir() / "settings.json"


@dataclass
class Settings:
    """All configurable values. Field names double as the JSON keys."""

    # Hotkey
    hotkey: str = field(default_factory=default_hotkey)

    # OCR
    model_tier: str = "balanced"  # fast | balanced | accurate
    language: str = "latin"  # see core.ocr.models.LANGUAGE_PACKS
    preload_model: bool = True
    execution_provider: str = "auto"  # auto | cpu | gpu

    # Preprocessing
    preprocessing_mode: str = "auto"  # auto | off | force

    # Behavior
    auto_copy: bool = True
    show_notifications: bool = True
    play_sound: bool = False
    launch_at_login: bool = False
    join_lines: str = "smart"  # smart | newline | space

    # Interface
    #: UI language (tray, dialogs) - independent of `language` (that's the
    #: text-recognition language). "de" is the code's source language; a
    #: change only takes effect after a restart, see `__main__.py`.
    ui_language: str = "de"  # de | en

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        """Reset bad values to defaults instead of crashing."""
        if self.model_tier not in ("fast", "balanced", "accurate"):
            log.warning("Unknown model_tier %r -> balanced", self.model_tier)
            self.model_tier = "balanced"
        if self.preprocessing_mode not in ("auto", "off", "force"):
            self.preprocessing_mode = "auto"
        if self.join_lines not in ("smart", "newline", "space"):
            self.join_lines = "smart"
        if self.execution_provider not in ("auto", "cpu", "gpu"):
            self.execution_provider = "auto"
        if self.ui_language not in ("de", "en"):
            self.ui_language = "de"
        if not isinstance(self.hotkey, str) or not self.hotkey.strip():
            self.hotkey = default_hotkey()

    # ---------------------------------------------------------------- IO

    @classmethod
    def load(cls, path: Path | None = None) -> "Settings":
        path = path or config_path()
        if not path.exists():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("settings.json does not contain an object")
        except Exception as exc:  # a broken file must never block startup
            log.warning("settings.json unreadable (%s) - using defaults", exc)
            return cls()

        known = {f.name for f in fields(cls)}
        clean: dict[str, Any] = {k: v for k, v in raw.items() if k in known}
        try:
            return cls(**clean)
        except TypeError as exc:
            log.warning("settings.json incompatible (%s) - using defaults", exc)
            return cls()

    def save(self, path: Path | None = None) -> None:
        """Atomic write: temp file first, then os.replace."""
        path = path or config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(asdict(self), indent=2, ensure_ascii=False)

        fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".settings-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        except Exception:
            Path(tmp).unlink(missing_ok=True)
            raise

    def copy(self) -> "Settings":
        return Settings(**asdict(self))
