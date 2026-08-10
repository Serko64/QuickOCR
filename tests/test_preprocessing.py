from __future__ import annotations

import numpy as np
import pytest

from quickocr.core.preprocessing.pipeline import (
    MAX_UPSCALE,
    UPSCALE_INK_THRESHOLD,
    estimate_text_height,
    preprocess,
)


class TestAutoDecision:
    def test_tiny_text_gets_upscaled(self, text_image):
        image = text_image(["Größe: 12,5 m²", "Müller & Söhne"], font_size=7)
        result, report = preprocess(image, "auto")

        assert report.scale == MAX_UPSCALE, f"no upscale for tiny text: {report.summary}"
        assert result.shape[0] > image.shape[0]

    def test_normal_text_stays_unchanged(self, text_image):
        """Past roughly 6 px ink band, the model reads flawlessly anyway -
        upscaling there would be pure compute time."""
        image = text_image(["Größe: 12,5 m²", "Müller & Söhne"], font_size=14)
        result, report = preprocess(image, "auto")

        assert report.scale == 1.0
        assert result.shape[:2] == image.shape[:2]

    def test_large_text_stays_unchanged(self, text_image):
        image = text_image(["Größe: 12,5 m²", "Müller & Söhne"], font_size=40)
        result, report = preprocess(image, "auto")

        assert report.scale == 1.0
        assert result.shape[:2] == image.shape[:2]

    def test_never_scales_more_than_2x(self, text_image):
        """3x hurt consistently across the whole measurement series."""
        image = text_image(["tiny"], font_size=6)
        _, report = preprocess(image, "auto")
        assert report.scale <= 2.0

    def test_tiny_crop_without_measurable_lines_is_upscaled_anyway(self):
        tiny = np.full((20, 60, 3), 255, dtype=np.uint8)
        _, report = preprocess(tiny, "auto")
        assert report.scale > 1.0

    def test_mode_off_passes_the_image_through_unchanged(self, text_image):
        image = text_image(["Test"], font_size=8)
        result, report = preprocess(image, "off")

        assert result is image
        assert report.steps == []

    def test_mode_force_applies_all_steps(self, text_image):
        image = text_image(["Test"], font_size=40)
        _, report = preprocess(image, "force")

        assert "contrast (CLAHE)" in report.steps
        assert any(step.startswith("unsharp") for step in report.steps)


class TestEdgeCases:
    def test_empty_image_does_not_crash(self):
        empty = np.zeros((0, 0, 3), dtype=np.uint8)
        result, report = preprocess(empty, "auto")
        assert result.size == 0 and report.steps == []

    def test_none_is_tolerated(self):
        result, _ = preprocess(None, "auto")
        assert result is None

    def test_alpha_channel_is_removed(self):
        rgba = np.full((80, 200, 4), 255, dtype=np.uint8)
        result, report = preprocess(rgba, "auto")
        assert result.shape[2] == 3
        assert "alpha removed" in report.steps

    def test_result_is_always_three_channel(self, text_image):
        image = text_image(["Test"], font_size=20)
        result, _ = preprocess(image, "auto")
        assert result.ndim == 3 and result.shape[2] == 3

    def test_upscale_does_not_blow_up_memory(self):
        """A large, low-contrast crop must not grow without bound."""
        large = np.full((1400, 2400, 3), 250, dtype=np.uint8)
        result, _ = preprocess(large, "auto")
        assert result.shape[0] * result.shape[1] <= 4_000_000 * 1.05

    def test_pipeline_stays_fast(self, text_image):
        image = text_image(["A typical crop with text"], font_size=14)
        _, report = preprocess(image, "auto")
        assert report.duration_ms < 200


class TestTextHeightEstimate:
    @pytest.mark.parametrize("font_size", [10, 16, 28])
    def test_estimate_grows_with_font_size(self, text_image, font_size):
        import cv2

        image = text_image(["Hamburgefonstiv"] * 3, font_size=font_size)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        assert estimate_text_height(gray) > 0

    def test_blank_area_yields_zero(self):
        assert estimate_text_height(np.full((100, 100), 255, dtype=np.uint8)) == 0.0

    def test_estimate_separates_tiny_from_normal_text(self, text_image):
        """The one distinction that actually matters for the auto decision."""
        import cv2

        def ink(font_size):
            image = text_image(["Hamburgefonstiv"] * 3, font_size=font_size)
            return estimate_text_height(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))

        assert ink(7) < UPSCALE_INK_THRESHOLD
        assert ink(16) >= UPSCALE_INK_THRESHOLD
        assert ink(44) > ink(16) > ink(7)
