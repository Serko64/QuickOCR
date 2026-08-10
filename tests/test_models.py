from __future__ import annotations

import pytest

from quickocr.core.ocr import models


class TestRegistry:
    def test_default_tier_and_language_exist(self):
        assert models.DEFAULT_TIER in models.MODEL_TIERS
        assert models.DEFAULT_LANGUAGE in models.LANGUAGE_PACKS

    @pytest.mark.parametrize("key", list(models.MODEL_TIERS))
    def test_every_tier_is_fully_described(self, key):
        tier = models.MODEL_TIERS[key]
        assert tier.label and tier.description
        assert tier.ocr_version in (models.V5, models.V6)


class TestResolution:
    def test_german_lands_on_ppocrv6(self):
        resolved = models.resolve("balanced", "latin")
        assert resolved.ocr_version == models.V6
        assert resolved.rec_lang == "de"
        assert resolved.notes == []

    def test_korean_falls_back_to_ppocrv5(self):
        """PP-OCRv6 doesn't know Korean - that must not turn into an error."""
        resolved = models.resolve("balanced", "korean")
        assert resolved.ocr_version == models.V5
        assert resolved.rec_lang == "korean"
        assert resolved.notes, "The fallback must be explainable to the UI"

    def test_japanese_bumps_the_model_size(self):
        """PP-OCRv6 tiny can't do Japanese."""
        resolved = models.resolve("fast", "japanese")
        assert resolved.rec_model_type == "small"
        assert resolved.notes

    def test_accurate_tier_uses_server_detection(self):
        resolved = models.resolve("accurate", "latin")
        assert resolved.ocr_version == models.V5
        assert resolved.det_model_type == "server"
        assert resolved.rec_lang == "latin"

    @pytest.mark.parametrize("tier", list(models.MODEL_TIERS))
    @pytest.mark.parametrize("language", list(models.LANGUAGE_PACKS))
    def test_every_combination_resolves(self, tier, language):
        resolved = models.resolve(tier, language)
        assert resolved.det_lang and resolved.rec_lang
        assert resolved.det_model_type and resolved.rec_model_type

    def test_unknown_values_fall_back_to_defaults(self):
        resolved = models.resolve("doesnotexist", "neitherdoesthis")
        assert resolved.tier.key == models.DEFAULT_TIER
        assert resolved.language.key == models.DEFAULT_LANGUAGE


class TestParameters:
    def test_rapidocr_parameters_are_complete(self):
        params = models.resolve("balanced", "latin").to_rapidocr_params(use_cls=True, threads=4)
        for key in ("Det.model_type", "Rec.model_type", "Det.ocr_version", "Rec.lang_type"):
            assert key in params
        assert params["EngineConfig.onnxruntime.intra_op_num_threads"] == 4

    def test_cache_tokens_point_to_both_models(self):
        tokens = models.resolve("balanced", "latin").cache_tokens
        assert len(tokens) == 2
        assert any("det" in token for token in tokens)
        assert any("rec" in token for token in tokens)
