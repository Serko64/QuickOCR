from __future__ import annotations

import json

from quickocr.core.config.settings import Settings


class TestRoundtrip:
    def test_speichern_und_laden_erhaelt_alle_werte(self, tmp_path):
        path = tmp_path / "settings.json"
        original = Settings(
            hotkey="Ctrl+Alt+7",
            model_tier="fast",
            language="english",
            preprocessing_mode="off",
            auto_copy=False,
            join_lines="newline",
        )
        original.save(path)

        loaded = Settings.load(path)
        assert loaded == original

    def test_datei_ist_lesbares_utf8_json(self, tmp_path):
        path = tmp_path / "settings.json"
        Settings().save(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["model_tier"] == "balanced"


class TestRobustheit:
    def test_fehlende_datei_liefert_defaults(self, tmp_path):
        assert Settings.load(tmp_path / "gibtsnicht.json") == Settings()

    def test_kaputtes_json_fuehrt_nicht_zum_absturz(self, tmp_path):
        path = tmp_path / "settings.json"
        path.write_text("{ das ist kein json", encoding="utf-8")
        assert Settings.load(path) == Settings()

    def test_json_mit_falschem_wurzeltyp(self, tmp_path):
        path = tmp_path / "settings.json"
        path.write_text("[1, 2, 3]", encoding="utf-8")
        assert Settings.load(path) == Settings()

    def test_unbekannte_schluessel_werden_ignoriert(self, tmp_path):
        """Aeltere oder neuere Versionen duerfen die Datei nicht unbrauchbar machen."""
        path = tmp_path / "settings.json"
        path.write_text(
            json.dumps({"model_tier": "fast", "aus_der_zukunft": True}), encoding="utf-8"
        )
        assert Settings.load(path).model_tier == "fast"

    def test_ungueltige_werte_fallen_auf_defaults_zurueck(self, tmp_path):
        path = tmp_path / "settings.json"
        path.write_text(
            json.dumps({"model_tier": "quantum", "join_lines": "?", "hotkey": ""}),
            encoding="utf-8",
        )
        loaded = Settings.load(path)
        assert loaded.model_tier == "balanced"
        assert loaded.join_lines == "smart"
        assert loaded.hotkey

    def test_speichern_laesst_keine_temporaerdateien_zurueck(self, tmp_path):
        path = tmp_path / "settings.json"
        Settings().save(path)
        Settings().save(path)
        assert [p.name for p in tmp_path.iterdir()] == ["settings.json"]
