"""Composing the crop from the monitor buffers.

This is where it shows if overlay coordinates and captured pixels drift
apart - the bug that manifests in the app as "selection misses the target".
"""

from __future__ import annotations

import numpy as np
import pytest

from quickocr.app import compose_selection, looks_black
from quickocr.core.geometry import Rect, ScreenInfo
from quickocr.platform.base import CapturedScreen


def capture(name, x, y, w, h, dpr, fill=None):
    physical = (int(w * dpr), int(h * dpr))
    image = np.zeros((physical[1], physical[0], 3), dtype=np.uint8)
    if fill is not None:
        image[:, :] = fill
    screen = ScreenInfo(name=name, logical=Rect(x, y, w, h), dpr=dpr, physical_size=physical)
    return CapturedScreen(screen=screen, image=image)


class TestSingleMonitor:
    def test_crop_has_the_expected_size(self):
        shot = capture("A", 0, 0, 1920, 1080, 1.0)
        result = compose_selection([shot], Rect(100, 50, 300, 200))
        assert result.shape[:2] == (200, 300)

    def test_retina_yields_double_the_pixel_count(self):
        """On a 2x display, 300x200 points must yield 600x400 pixels."""
        shot = capture("A", 0, 0, 1440, 900, 2.0)
        result = compose_selection([shot], Rect(100, 50, 300, 200))
        assert result.shape[:2] == (400, 600)

    def test_crop_comes_from_the_right_spot(self):
        shot = capture("A", 0, 0, 800, 600, 1.0)
        shot.image[100:150, 200:300] = 255  # marker in the buffer

        result = compose_selection([shot], Rect(200, 100, 100, 50))
        assert result.min() == 255, "crop does not sit on the marker"

    def test_monitor_with_negative_origin(self):
        shot = capture("Left", -1920, 0, 1920, 1080, 1.0)
        shot.image[0:100, 0:100] = 255

        result = compose_selection([shot], Rect(-1920, 0, 100, 100))
        assert result.shape[:2] == (100, 100)
        assert result.min() == 255


class TestMultipleMonitors:
    def test_selection_lands_on_the_right_monitor(self):
        left = capture("A", 0, 0, 1920, 1080, 1.0, fill=10)
        right = capture("B", 1920, 0, 1280, 800, 1.0, fill=200)

        result = compose_selection([left, right], Rect(2000, 100, 100, 100))
        assert int(result.mean()) == 200

    def test_selection_across_the_boundary_is_composed(self):
        left = capture("A", 0, 0, 1920, 1080, 1.0, fill=10)
        right = capture("B", 1920, 0, 1280, 800, 1.0, fill=200)

        result = compose_selection([left, right], Rect(1820, 100, 200, 100))
        assert result.shape[:2] == (100, 200)
        # Left half from the left monitor, right half from the right one
        assert int(result[:, :100].mean()) == 10
        assert int(result[:, 100:].mean()) == 200

    def test_mixed_dpi_yields_a_gapless_image(self):
        """Retina + non-Retina: the result must not have any black stripes."""
        left = capture("A", 0, 0, 1920, 1080, 1.0, fill=10)
        right = capture("B", 1920, 0, 1440, 900, 2.0, fill=200)

        result = compose_selection([left, right], Rect(1870, 100, 100, 40))
        assert result.shape[:2] == (80, 200)  # normalized to 2x
        assert result.min() > 0, "unfilled pixels in the composed image"


class TestEdgeCases:
    def test_no_capture_yields_no_result(self):
        assert compose_selection([], Rect(0, 0, 100, 100)) is None

    def test_selection_outside_all_monitors(self):
        shot = capture("A", 0, 0, 1920, 1080, 1.0)
        assert compose_selection([shot], Rect(5000, 5000, 100, 100)) is None

    def test_empty_selection(self):
        shot = capture("A", 0, 0, 1920, 1080, 1.0)
        assert compose_selection([shot], Rect(10, 10, 0, 0)) is None


class TestBlackDetection:
    def test_black_image_is_detected(self):
        assert looks_black(np.zeros((100, 100, 3), dtype=np.uint8))

    def test_nearly_black_image_is_detected(self):
        assert looks_black(np.full((100, 100, 3), 5, dtype=np.uint8))

    def test_normal_image_is_not_falsely_flagged(self):
        image = np.zeros((100, 100, 3), dtype=np.uint8)
        image[0, 0] = 200  # a single bright pixel is enough
        assert not looks_black(image)

    @pytest.mark.parametrize("image", [None, np.zeros((0, 0, 3), dtype=np.uint8)])
    def test_no_image_does_not_count_as_black(self, image):
        assert not looks_black(image)
