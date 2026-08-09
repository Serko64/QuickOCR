from __future__ import annotations

import pytest

from quickocr.core.ocr import models


class TestRegistry:
    def test_default_stufe_und_sprache_existieren(self):
        assert models.DEFAULT_TIER in models.MODEL_TIERS
        assert models.DEFAULT_LANGUAGE in models.LANGUAGE_PACKS

    @pytest.mark.parametrize("key", list(models.MODEL_TIERS))
    def test_jede_stufe_ist_vollstaendig_beschrieben(self, key):
        tier = models.MODEL_TIERS[key]
        assert tier.label and tier.description
        assert tier.ocr_version in (models.V5, models.V6)


class TestAufloesung:
    def test_deutsch_landet_auf_ppocrv6(self):
        resolved = models.resolve("balanced", "latin")
        assert resolved.ocr_version == models.V6
        assert resolved.rec_lang == "de"
        assert resolved.notes == []

    def test_koreanisch_weicht_auf_ppocrv5_aus(self):
        """PP-OCRv6 kennt kein Koreanisch - das darf nicht zum Fehler fuehren."""
        resolved = models.resolve("balanced", "korean")
        assert resolved.ocr_version == models.V5
        assert resolved.rec_lang == "korean"
        assert resolved.notes, "Der Wechsel muss der UI erklaerbar sein"

    def test_japanisch_hebt_die_modellgroesse_an(self):
        """PP-OCRv6 tiny kann kein Japanisch."""
        resolved = models.resolve("fast", "japanese")
        assert resolved.rec_model_type == "small"
        assert resolved.notes

    def test_genaue_stufe_nutzt_die_server_detektion(self):
        resolved = models.resolve("accurate", "latin")
        assert resolved.ocr_version == models.V5
        assert resolved.det_model_type == "server"
        assert resolved.rec_lang == "latin"

    @pytest.mark.parametrize("tier", list(models.MODEL_TIERS))
    @pytest.mark.parametrize("language", list(models.LANGUAGE_PACKS))
    def test_jede_kombination_ist_aufloesbar(self, tier, language):
        resolved = models.resolve(tier, language)
        assert resolved.det_lang and resolved.rec_lang
        assert resolved.det_model_type and resolved.rec_model_type

    def test_unbekannte_werte_fallen_auf_defaults_zurueck(self):
        resolved = models.resolve("gibtsnicht", "auchnicht")
        assert resolved.tier.key == models.DEFAULT_TIER
        assert resolved.language.key == models.DEFAULT_LANGUAGE


class TestParameter:
    def test_rapidocr_parameter_sind_vollstaendig(self):
        params = models.resolve("balanced", "latin").to_rapidocr_params(use_cls=True, threads=4)
        for key in ("Det.model_type", "Rec.model_type", "Det.ocr_version", "Rec.lang_type"):
            assert key in params
        assert params["EngineConfig.onnxruntime.intra_op_num_threads"] == 4

    def test_cache_tokens_zeigen_auf_beide_modelle(self):
        tokens = models.resolve("balanced", "latin").cache_tokens
        assert len(tokens) == 2
        assert any("det" in token for token in tokens)
        assert any("rec" in token for token in tokens)
