"""Arcs: the geometry, and the keys L and A in the window. Run as the rest."""
from __future__ import annotations

import math

import pytest

from test_livepath import (V, Qt, click, closed_solid, ctx, motor, rect,
                            volume, window)  # noqa: F401 - the fixture too


def half_circle(segments=None):
    return motor.arc_or_line(V(0, 0, 0), V(2, 2, 0), V(4, 0, 0), segments)


@pytest.mark.parametrize("through, mid", [
    (V(2, 2, 0), (2, 2)),
    (V(2, -2, 0), (2, -2)),
    (V(0.5857864, 1.4142136, 0), (2, 2)),     # any point of the same arc
])
def test_an_arc_goes_through_the_three_points(through, mid):
    arc = motor.arc_or_line(V(0, 0, 0), through, V(4, 0, 0))
    assert arc.kind == "arc"
    assert arc.radius == pytest.approx(2, abs=1e-4)
    assert (arc.point(0.5) - V(*mid, 0)).length() < 1e-4
    pts = arc.polyline()
    assert len(pts) == 25
    assert (pts[0] - V(0, 0, 0)).length() < 1e-6
    assert (pts[-1] - V(4, 0, 0)).length() < 1e-6


def test_an_arc_past_half_a_turn():
    arc = motor.arc_or_line(V(2, 0, 0), V(-2, 0, 0), V(0, -2, 0))
    assert arc.sweep == pytest.approx(1.5 * math.pi, abs=1e-5)


def test_three_points_in_line_make_a_line():
    assert motor.arc_or_line(V(0, 0, 0), V(1, 0, 0), V(2, 0, 0)).kind == "line"


def test_copies_are_spread_over_the_whole_arc():
    spots = motor.stations([half_circle()], spacing=1.0, fit=True)
    assert len(spots) == 8                 # 6.28 m: seven equal gaps
    for p, d in spots:
        assert (p - V(2, 0, 0)).length() == pytest.approx(2, abs=1e-4)
        assert abs(V.dotProduct(d, p - V(2, 0, 0))) < 1e-4    # tangent
    gaps = [(b[0] - a[0]).length() for a, b in zip(spots, spots[1:])]
    assert max(gaps) - min(gaps) < 1e-4
    exact = motor.stations([half_circle()], spacing=1.0, fit=False,
                           upright=False)
    assert len(exact) == 7


def test_a_line_then_an_arc_share_one_copy_at_the_joint():
    spans = [motor.Line(V(-2, 0, 0), V(0, 0, 0)), half_circle()]
    spots = motor.stations(spans, spacing=1.0)
    at_joint = [p for p, _ in spots if (p - V(0, 0, 0)).length() < 1e-4]
    assert len(at_joint) == 1 and len(spots) == 10


@pytest.mark.parametrize("segments, walls", [(None, 24), (8, 8)])
def test_a_curved_wall(segments, walls):
    g = motor.build_wall(rect(), motor.polyline([half_circle(segments)]))
    assert closed_solid(g.mesh)
    assert len(g.mesh.faces) == walls * 4 + 2
    assert volume(g.mesh) == pytest.approx(0.4 * math.pi * 2, rel=0.03)


def key_press(win, k, text=""):
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QKeyEvent
    win.viewport.keyPressEvent(QKeyEvent(QEvent.KeyPress, k, Qt.NoModifier,
                                         text))


def test_l_and_a_switch_between_line_and_arc(window):  # noqa: F811
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QKeyEvent
    win, panel = window
    panel.draw.click()
    tool, vp = panel.tool, win.viewport
    # The window's Line and Arc shortcuts leave these keys to the pencil.
    for k, t in ((Qt.Key_A, "a"), (Qt.Key_L, "l")):
        ev = QKeyEvent(QEvent.ShortcutOverride, k, Qt.NoModifier, t)
        ev.ignore()
        vp.event(ev)
        assert ev.isAccepted()
    click(win, tool, 0, 0)
    click(win, tool, 4, 0)
    key_press(win, Qt.Key_A, "a")
    assert vp.active_tool is tool and tool.draw_kind == "arc"
    assert tool.magnetic_axis_deg is None
    click(win, tool, 6, 2)                          # the passing point
    assert tool.through is not None and len(tool.spans) == 1
    tool.on_hover(ctx(win, 4, 4))
    assert " · R " in tool.value_label()[0]      # chord and radius
    assert len(tool.preview_faces()) > 20           # the curve, live
    click(win, tool, 4, 4)
    assert [s.kind for s in tool.spans] == ["line", "arc"]
    assert tool.through is None
    # Ctrl+Z takes the arc's end back, then its passing point.
    win._on_undo()
    assert tool.through is not None and len(tool.spans) == 1
    win._on_undo()
    assert tool.through is None and len(tool.spans) == 1
    click(win, tool, 6, 2)
    click(win, tool, 4, 4)
    key_press(win, Qt.Key_L, "l")
    assert tool.draw_kind == "line" and tool.magnetic_axis_deg == 3.0
    click(win, tool, 0, 4)
    before = len(vp.scene.groups)
    click(win, tool, 0, 0, kind="close")
    assert len(vp.scene.groups) == before + 1
    made = vp.scene.groups[-1]
    assert made.ext["livepath"]["closed"] and closed_solid(made.mesh)


def test_starting_with_an_arc_and_closing_with_one(window):  # noqa: F811
    win, panel = window
    panel.draw.click()
    tool, vp = panel.tool, win.viewport
    key_press(win, Qt.Key_A, "a")
    for x, y in ((0, 0), (2, 2), (4, 0)):
        click(win, tool, x, y)
    assert len(tool.spans) == 1 and tool.spans[0].kind == "arc"
    click(win, tool, 2, -2)
    before = len(vp.scene.groups)
    click(win, tool, 0, 0, kind="close")
    assert len(vp.scene.groups) == before + 1
    assert closed_solid(vp.scene.groups[-1].mesh)


def test_repeating_along_an_arc_in_the_window(window):  # noqa: F811
    from test_livepath import box
    win, panel = window
    vp = win.viewport
    post = box(10, 10, 0, 0.1, 0.1, 1.0)
    vp.scene.groups.append(post)
    vp.scene.selection.clear()
    vp.scene.selection.add(post)
    panel.mode.buttons["repeat"].click()
    panel.draw.click()
    tool = panel.tool
    key_press(win, Qt.Key_A, "a")
    for x, y in ((0, 0), (2, 2), (4, 0)):
        click(win, tool, x, y)
    key_press(win, Qt.Key_Return, chr(13))
    made = vp.scene.groups[-1]
    assert len(made.children) == 8
    assert made.ext["livepath"]["spans"][0][0] == "arc"


def test_typed_segments_and_a_lone_passing_point(window):  # noqa: F811
    win, panel = window
    panel.draw.click()
    tool, vp = panel.tool, win.viewport
    click(win, tool, 0, 0)
    key_press(win, Qt.Key_A, "a")
    click(win, tool, 2, 2)
    tool.on_hover(ctx(win, 4, 0))
    for k, t in ((Qt.Key_8, "8"), (Qt.Key_S, "s")):
        key_press(win, k, t)
    key_press(win, Qt.Key_Return, chr(13))
    assert tool.arc_segments == 8
    assert len(motor.polyline(tool._pending()[0])) == 9
    before = len(vp.scene.groups)
    key_press(win, Qt.Key_Return, chr(13))         # only a passing point
    assert len(vp.scene.groups) == before and not tool.points


def hard_edges(mesh):
    return [e for e in mesh.edges if not e.soft]


@pytest.mark.parametrize("height", [0.0, 1.5])
def test_a_curved_wall_shows_no_seams(height):
    # Level, a wall; climbing, a handrail.
    spans = [motor.arc_or_line(V(0, 0, 0), V(2, 2, height), V(4, 0, 0))]
    g = motor.build_wall(rect(0.2, 2.0 if height == 0 else 0.1),
                         motor.polyline(spans),
                         smooth=motor.arc_joints(spans))
    # Left drawn: the four long edges of each segment and the two ends.
    n = spans[0].count()
    assert n == (24 if height == 0 else 28)       # past half a turn
    assert len(hard_edges(g.mesh)) == n * 4 + 8
    assert closed_solid(g.mesh)


def test_the_corners_and_the_joints_with_straight_spans_stay_drawn():
    spans = [motor.Line(V(-2, 0, 0), V(0, 0, 0)),
             motor.arc_or_line(V(0, 0, 0), V(2, 2, 0), V(4, 0, 0)),
             motor.Line(V(4, 0, 0), V(6, 0, 0))]
    g = motor.build_wall(rect(), motor.polyline(spans),
                         smooth=motor.arc_joints(spans))
    # 26 segments x 4 long edges; rings at both ends and at the two joints.
    assert len(hard_edges(g.mesh)) == 26 * 4 + 4 * 4


def test_a_very_coarse_arc_keeps_its_corners():
    spans = [half_circle(4)]                  # 45 degrees at each seam
    g = motor.build_wall(rect(), motor.polyline(spans),
                         smooth=motor.arc_joints(spans))
    vertical = [e for e in g.mesh.edges
                if abs(e.a.z() - e.b.z()) > 1 and not e.soft]
    assert len(vertical) == 10
    _faces, lines = motor.wall_preview(rect(), motor.polyline(spans),
                                       smooth=motor.arc_joints(spans))
    assert sum(abs(a.z() - b.z()) > 1 for a, b in lines) == 10


def test_the_preview_shows_no_seams_either():
    spans = [half_circle()]
    pts, joints = motor.polyline(spans), motor.arc_joints(spans)
    _faces, plain = motor.wall_preview(rect(), pts)
    _faces, smooth = motor.wall_preview(rect(), pts, smooth=joints)
    assert len(plain) - len(smooth) == len(joints) * 4


def test_the_pencil_softens_the_arcs(window):  # noqa: F811
    win, panel = window
    panel.draw.click()
    tool, vp = panel.tool, win.viewport
    key_press(win, Qt.Key_A, "a")
    for x, y in ((0, 0), (2, 2), (4, 0)):
        click(win, tool, x, y)
    key_press(win, Qt.Key_Return, chr(13))
    assert len(hard_edges(vp.scene.groups[-1].mesh)) == 24 * 4 + 8
