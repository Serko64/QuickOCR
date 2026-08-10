"""Multi-monitor coordinates - the part that, in practice, is the first thing
to go wrong with mixed DPI."""

from __future__ import annotations

import pytest

from quickocr.core.geometry import Rect, ScreenInfo, VirtualDesktop


def screen(name, x, y, w, h, dpr):
    return ScreenInfo(
        name=name,
        logical=Rect(x, y, w, h),
        dpr=dpr,
        physical_size=(int(round(w * dpr)), int(round(h * dpr))),
    )


class TestRect:
    def test_from_points_normalizes_a_reverse_drag(self):
        assert Rect.from_points(300, 200, 100, 50) == Rect(100, 50, 200, 150)

    def test_intersect_without_overlap_is_empty(self):
        assert Rect(0, 0, 10, 10).intersect(Rect(50, 50, 10, 10)).is_empty


class TestScreenInfo:
    @pytest.mark.parametrize("dpr", [1.0, 1.25, 1.5, 2.0])
    def test_full_screen_selection_yields_the_whole_buffer(self, dpr):
        s = screen("A", 0, 0, 1920, 1080, dpr)
        physical = s.to_physical(s.logical)
        assert (physical.w, physical.h) == s.physical_size
        assert (physical.x, physical.y) == (0, 0)

    def test_retina_doubles_the_coordinates(self):
        s = screen("A", 0, 0, 1440, 900, 2.0)
        assert s.to_physical(Rect(100, 50, 200, 100)) == Rect(200, 100, 400, 200)

    def test_monitor_left_of_the_primary_monitor(self):
        """Negative coordinates must resolve relative to the monitor."""
        s = screen("Left", -1920, 0, 1920, 1080, 1.0)
        assert s.to_physical(Rect(-1920, 0, 100, 100)) == Rect(0, 0, 100, 100)
        assert s.to_physical(Rect(-920, 40, 100, 100)) == Rect(1000, 40, 100, 100)

    def test_selection_is_clamped_to_the_buffer(self):
        s = screen("A", 0, 0, 800, 600, 1.5)
        physical = s.to_physical(Rect(700, 500, 400, 400))
        assert physical.right <= s.physical_size[0]
        assert physical.bottom <= s.physical_size[1]

    def test_odd_scaling_uses_the_real_size_ratio(self):
        """At 125%, Qt rounds the logical size - the mapping must not."""
        s = ScreenInfo("A", Rect(0, 0, 1536, 864), 1.25, (1920, 1080))
        physical = s.to_physical(Rect(0, 0, 1536, 864))
        assert (physical.w, physical.h) == (1920, 1080)


class TestVirtualDesktop:
    def test_total_extent_across_multiple_monitors(self):
        desktop = VirtualDesktop(
            [screen("A", 0, 0, 1920, 1080, 1.0), screen("B", -1280, -200, 1280, 1024, 1.0)]
        )
        assert desktop.bounds == Rect(-1280, -200, 3200, 1280)

    def test_selection_on_secondary_monitor_hits_its_buffer(self):
        desktop = VirtualDesktop(
            [screen("A", 0, 0, 1920, 1080, 1.0), screen("B", 1920, 0, 1280, 800, 2.0)]
        )
        parts = desktop.split(Rect(2020, 100, 200, 100))
        assert len(parts) == 1
        assert parts[0].screen.name == "B"
        # Local (100, 100) on a 2x display -> (200, 200) in the buffer
        assert parts[0].source == Rect(200, 200, 400, 200)

    def test_selection_across_a_monitor_boundary_is_split(self):
        desktop = VirtualDesktop(
            [screen("A", 0, 0, 1920, 1080, 1.0), screen("B", 1920, 0, 1280, 800, 1.0)]
        )
        parts = desktop.split(Rect(1820, 100, 200, 50))
        assert {p.screen.name for p in parts} == {"A", "B"}
        # The parts must neither overlap nor leave gaps in the result image
        parts.sort(key=lambda p: p.dest.x)
        assert parts[0].dest.x == 0
        assert parts[0].dest.right == parts[1].dest.x
        assert sum(p.dest.w for p in parts) == 200

    def test_mixed_dpi_uses_the_highest_resolution(self):
        """The Retina portion must not be downscaled to the 1x resolution."""
        desktop = VirtualDesktop(
            [screen("A", 0, 0, 1920, 1080, 1.0), screen("B", 1920, 0, 1440, 900, 2.0)]
        )
        selection = Rect(1870, 100, 100, 40)
        assert desktop.output_scale(selection) == 2.0
        assert desktop.output_size(selection) == (200, 80)

        parts = {p.screen.name: p for p in desktop.split(selection)}
        assert parts["A"].source == Rect(1870, 100, 50, 40)  # 1x buffer
        assert parts["A"].dest == Rect(0, 0, 100, 80)  # brought to 2x
        assert parts["B"].source == Rect(0, 200, 100, 80)  # 2x buffer

    def test_empty_selection_yields_no_parts(self):
        desktop = VirtualDesktop([screen("A", 0, 0, 1920, 1080, 1.0)])
        assert desktop.split(Rect(0, 0, 0, 0)) == []

    def test_selection_outside_all_monitors(self):
        desktop = VirtualDesktop([screen("A", 0, 0, 1920, 1080, 1.0)])
        assert desktop.split(Rect(5000, 5000, 100, 100)) == []

    def test_desktop_needs_at_least_one_monitor(self):
        with pytest.raises(ValueError):
            VirtualDesktop([])
