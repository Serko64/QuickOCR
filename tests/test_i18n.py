"""i18n infrastructure: default behavior without a translator, the compiled
translation, and `Settings.ui_language` validation.

Needs a QCoreApplication instance because both `QCoreApplication.translate()`
and `QTranslator` depend on it - `pytest-qt`'s session-wide `qapp` fixture
covers that; no visible window is needed.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QTranslator

from quickocr.core.config.settings import Settings

I18N_DIR = Path(__file__).resolve().parents[1] / "assets" / "i18n"
QM_FILE = I18N_DIR / "quickocr_en.qm"


class TestWithoutTranslator:
    def test_german_source_text_comes_back_unchanged(self, qapp):
        assert QCoreApplication.translate("TrayMenu", "Text erfassen") == "Text erfassen"

    def test_unknown_context_still_returns_the_source_text(self, qapp):
        assert QCoreApplication.translate("DoesNotExist", "Something") == "Something"


@pytest.fixture
def english_translator(qapp):
    if not QM_FILE.exists():
        pytest.skip(f"{QM_FILE} missing - run packaging/update_translations.py first")

    translator = QTranslator()
    assert translator.load(str(QM_FILE)), f"could not load {QM_FILE}"
    qapp.installTranslator(translator)
    yield translator
    qapp.removeTranslator(translator)


class TestWithEnglishTranslator:
    @pytest.mark.parametrize(
        ("context", "source", "expected"),
        [
            ("TrayMenu", "Text erfassen", "Capture Text"),
            ("TrayMenu", "{0} beenden", "Quit {0}"),
            ("SettingsDialog", "Allgemein", "General"),
            ("QuickOcrApp", "Bereit", "Ready"),
            ("Hotkey", "Ungueltige Tastenkombination: {0}", "Invalid keyboard shortcut: {0}"),
            ("ModelTier", "Ausgewogen (empfohlen)", "Balanced (recommended)"),
            ("LanguagePack", "Deutsch / Englisch / Latein", "German / English / Latin"),
        ],
    )
    def test_known_strings_are_translated(
        self, english_translator, context, source, expected
    ):
        assert QCoreApplication.translate(context, source) == expected

    def test_placeholders_stay_usable_with_format(self, english_translator):
        translated = QCoreApplication.translate("QuickOcrApp", "{0} laeuft")
        assert translated.format("QuickOCR") == "QuickOCR is running"

    def test_model_registry_helpers_translate_lazily(self, english_translator):
        from quickocr.core.ocr.models import MODEL_TIERS, tr_tier_label

        assert tr_tier_label(MODEL_TIERS["balanced"]) == "Balanced (recommended)"


class TestUiLanguageSetting:
    def test_default_is_german(self):
        assert Settings().ui_language == "de"

    @pytest.mark.parametrize("value", ["de", "en"])
    def test_valid_values_are_kept(self, value):
        settings = Settings(ui_language=value)
        settings.validate()
        assert settings.ui_language == value

    def test_invalid_value_falls_back_to_german(self):
        settings = Settings(ui_language="fr")
        settings.validate()
        assert settings.ui_language == "de"

    def test_roundtrip_via_save_load(self, tmp_path):
        path = tmp_path / "settings.json"
        Settings(ui_language="en").save(path)
        assert Settings.load(path).ui_language == "en"
