"""The wall's profile held vertical or square to the path."""
from __future__ import annotations

import math

import pytest

from test_livepath import (V, Qt, bounds, click, closed_solid, ctx, motor, rect,
                           volume, window)  # noqa: F401 - the fixture too

SLOPE = [V(0, 0, 0), V(3, 0, 4)]                 # 3 m along, 4 m up


def wall(path, section, closed=False, profile=None, **kw):
    return motor.build_wall(profile or rect(0.1, 1.0), path, closed,
                            section=section, **kw)


def test_vertical_keeps_the_height_plumb_on_a_slope():
    g = wall(SLOPE, "upright")
    lo, hi = bounds(g)
    assert hi[2] - lo[2] == pytest.approx(5.0, abs=1e-5)    # 4 up + 1 plumb
    assert closed_solid(g.mesh)
    # Its ends are in vertical planes: x is the same all over each of them.
    ends = {round(v.position.x(), 5) for v in g.mesh.vertices}
    assert ends == {0.0, 3.0}
    assert volume(g.mesh) == pytest.approx(0.1 * 1.0 * 3.0, abs=1e-5)


def test_perpendicular_keeps_the_profile_square_to_the_path():
    g = wall(SLOPE, "normal")
    assert volume(g.mesh) == pytest.approx(0.1 * 1.0 * 5.0, abs=1e-5)
    xs = {round(v.position.x(), 5) for v in g.mesh.vertices}
    assert len(xs) > 2                           # the ends lean


@pytest.mark.parametrize("section", ["upright", "normal"])
def test_on_the_level_both_are_the_same_wall(section):
    g = wall([V(0, 0, 0), V(4, 0, 0), V(4, 3, 0)], section)
    assert closed_solid(g.mesh)
    assert volume(g.mesh) == pytest.approx(7 * 0.1, abs=1e-4)


@pytest.mark.parametrize("path", [
    [V(0, 0, 0), V(4, 0, 1), V(4, 3, 1), V(0, 3, 2)],
    [V(0, 0, 0), V(0, 3, 1), V(4, 3, 1), V(4, 0, 0)],
])
def test_vertical_closes_and_mitres_climbing_corners(path):
    g = wall(path, "upright", closed=True)
    assert closed_solid(g.mesh)
    assert volume(g.mesh) > 0
    # Plumb everywhere: the profile's vertical edges are all vertical.
    tall = [e for e in g.mesh.edges if abs(e.a.z() - e.b.z()) > 0.5
            and abs(e.a.x() - e.b.x()) + abs(e.a.y() - e.b.y()) < 1e-6]
    assert len(tall) >= 8


def test_a_vertical_climb_up_a_curve_is_plumb_and_smooth():
    spans = [motor.arc_or_line(V(0, 0, 0), V(2, 2, 0.8), V(4, 0, 1.6))]
    path = motor.polyline(spans)
    g = wall(path, "upright", smooth=motor.arc_joints(spans))
    assert closed_solid(g.mesh)
    # Every plumb edge of the profile is exactly the profile's height.
    tall = [e for e in g.mesh.edges
            if abs(e.a.x() - e.b.x()) + abs(e.a.y() - e.b.y()) < 1e-6
            and abs(e.a.z() - e.b.z()) > 1e-6]
    assert len(tall) >= 2 * spans[0].count()
    assert all(abs(e.a.z() - e.b.z()) == pytest.approx(1.0, abs=1e-4)
               for e in tall)
    assert len([e for e in g.mesh.edges if not e.soft]) == \
        spans[0].count() * 4 + 8


def test_a_path_straight_up_falls_back_to_the_perpendicular_profile():
    g = wall([V(0, 0, 0), V(0, 0, 3)], "upright")
    assert g is not None and closed_solid(g.mesh)
    assert volume(g.mesh) == pytest.approx(0.1 * 1.0 * 3.0, abs=1e-5)


def test_turning_straight_back_makes_nothing():
    assert wall([V(0, 0, 0), V(4, 0, 0), V(1, 0, 0)], "upright") is None
    assert wall([V(0, 0, 0), V(4, 0, 0), V(1, 0, 0)], "normal") is None
    # Climbing, it is no 180 degrees in space: only the vertical profile,
    # which is mitred in plan, cannot do it.
    back = [V(0, 0, 0), V(4, 0, 1), V(1, 0, 2)]
    assert wall(back, "upright") is None
    assert wall(back, "normal") is not None


def test_the_preview_follows_the_section():
    for section, ends in (("upright", {0.0, 3.0}), ("normal", None)):
        faces, lines = motor.wall_preview(rect(0.1, 1.0), SLOPE,
                                          section=section)
        assert len(faces) == 6 and lines
        xs = {round(p.x(), 5) for f in faces for p in f.vertices}
        if ends:
            assert xs == ends
        else:
            assert len(xs) > 2


def test_the_group_remembers_the_section():
    assert wall(SLOPE, "upright").ext["livepath"]["section"] == "upright"
    assert wall(SLOPE, "normal").ext["livepath"]["section"] == "normal"


def test_the_panel_chooses_it_and_the_pencil_obeys(window):  # noqa: F811
    win, panel = window
    s, tool, vp = panel.settings, panel.tool, win.viewport
    assert s.section == "upright"                    # the default
    assert panel.section.buttons["upright"].isChecked()
    panel.section.buttons["normal"].click()
    assert s.section == "normal" and not panel.section.buttons["upright"].isChecked()
    panel.draw.click()
    click(win, tool, 0, 0, 0)
    click(win, tool, 3, 0, 4, kind="endpoint")
    tool.on_key(vp, int(Qt.Key_Return), Qt.NoModifier)
    made = vp.scene.groups[-1]
    assert made.ext["livepath"]["section"] == "normal"
    assert volume(made.mesh) == pytest.approx(0.15 * 2.5 * 5.0, abs=1e-3)
    panel.section.buttons["upright"].click()
    click(win, tool, 0, 0, 0)
    click(win, tool, 3, 0, 4, kind="endpoint")
    tool.on_key(vp, int(Qt.Key_Return), Qt.NoModifier)
    assert volume(vp.scene.groups[-1].mesh) == pytest.approx(
        0.15 * 2.5 * 3.0, abs=1e-3)
