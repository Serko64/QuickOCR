from __future__ import annotations

import json

from quickocr.core.config.settings import Settings


class TestRoundtrip:
    def test_save_and_load_preserves_all_values(self, tmp_path):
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

    def test_file_is_readable_utf8_json(self, tmp_path):
        path = tmp_path / "settings.json"
        Settings().save(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["model_tier"] == "balanced"


class TestRobustness:
    def test_missing_file_yields_defaults(self, tmp_path):
        assert Settings.load(tmp_path / "doesnotexist.json") == Settings()

    def test_broken_json_does_not_crash(self, tmp_path):
        path = tmp_path / "settings.json"
        path.write_text("{ this is not json", encoding="utf-8")
        assert Settings.load(path) == Settings()

    def test_json_with_wrong_root_type(self, tmp_path):
        path = tmp_path / "settings.json"
        path.write_text("[1, 2, 3]", encoding="utf-8")
        assert Settings.load(path) == Settings()

    def test_unknown_keys_are_ignored(self, tmp_path):
        """Older or newer versions must not render the file unusable."""
        path = tmp_path / "settings.json"
        path.write_text(
            json.dumps({"model_tier": "fast", "from_the_future": True}), encoding="utf-8"
        )
        assert Settings.load(path).model_tier == "fast"

    def test_invalid_values_fall_back_to_defaults(self, tmp_path):
        path = tmp_path / "settings.json"
        path.write_text(
            json.dumps({"model_tier": "quantum", "join_lines": "?", "hotkey": ""}),
            encoding="utf-8",
        )
        loaded = Settings.load(path)
        assert loaded.model_tier == "balanced"
        assert loaded.join_lines == "smart"
        assert loaded.hotkey

    def test_saving_leaves_no_temp_files_behind(self, tmp_path):
        path = tmp_path / "settings.json"
        Settings().save(path)
        Settings().save(path)
        assert [p.name for p in tmp_path.iterdir()] == ["settings.json"]
