"""The extension inside a real IngeTrazo window (offscreen).

    INGETRAZO_SRC=<IngeTrazo checkout> QT_QPA_PLATFORM=offscreen \\
        uv run --no-project --with pyside6 --with numpy --with pytest \\
        python -m pytest tests
"""
from __future__ import annotations

import math
import os
import sys
import tempfile
from pathlib import Path

import pytest

# The windows these tests open keep their autosave, settings and logs in a
# throwaway folder: never in the user's (a session of theirs may be open).
_HOME = tempfile.mkdtemp(prefix="livepath-tests-")
for _var in ("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME", "XDG_CONFIG_HOME"):
    os.environ[_var] = _HOME

_SRC = os.environ.get("INGETRAZO_SRC")
if not _SRC or not (Path(_SRC) / "core" / "group.py").is_file():
    pytest.skip("set INGETRAZO_SRC to an IngeTrazo checkout",
                allow_module_level=True)
sys.path.insert(0, _SRC)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QCoreApplication, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QMatrix4x4, QVector3D as V  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from core.group import Group, placement_points  # noqa: E402
from core.mesh import Mesh  # noqa: E402
from tools.base import ToolContext  # noqa: E402

import livepath  # noqa: E402
from livepath import motor, panel as pd_panel  # noqa: E402

_app = QApplication.instance() or QApplication([])
QCoreApplication.setOrganizationName("livepath-tests")
QCoreApplication.setApplicationName("livepath-tests")


# ---- Helpers ------------------------------------------------------------------

def bounds(group):
    pts = placement_points(group)
    return pts.min(axis=0), pts.max(axis=0)


def volume(mesh):
    total = 0.0
    for f in mesh.faces:
        for a, b, c in f.triangulate():
            total += V.dotProduct(a, V.crossProduct(b, c)) / 6.0
    return total


def closed_solid(mesh):
    return all(len(e.faces) == 2 for e in mesh.edges)


def box(x0, y0, z0, dx, dy, dz):
    m = Mesh()
    p = [V(x, y, z) for z in (z0, z0 + dz) for y in (y0, y0 + dy)
         for x in (x0, x0 + dx)]
    for ring in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3),
                 (0, 4, 6, 2), (1, 3, 7, 5)):
        m.add_face([p[i] for i in ring])
    return Group(m, name="Post")


def rect(w=0.2, h=2.0, align="center"):
    return motor.align_profile(motor.rectangle_profile(w, h), align)


# ---- Wall ---------------------------------------------------------------------

@pytest.mark.parametrize("align, ys", [
    ("center", (-0.1, 0.1)),
    ("left", (-0.2, 0.0)),    # the line is the wall's left side: it grows right
    ("right", (0.0, 0.2)),
])
def test_a_straight_wall_sits_where_the_side_says(align, ys):
    g = motor.build_wall(rect(align=align), [V(0, 0, 0), V(4, 0, 0)])
    lo, hi = bounds(g)
    assert lo == pytest.approx((0, ys[0], 0), abs=1e-5)
    assert hi == pytest.approx((4, ys[1], 2), abs=1e-5)
    assert closed_solid(g.mesh)
    assert volume(g.mesh) == pytest.approx(4 * 0.2 * 2, abs=1e-4)


def test_corners_are_mitred():
    g = motor.build_wall(rect(), [V(0, 0, 0), V(4, 0, 0), V(4, 3, 0)])
    assert closed_solid(g.mesh)
    assert volume(g.mesh) == pytest.approx(7 * 0.2 * 2, abs=1e-4)
    _lo, hi = bounds(g)
    assert hi == pytest.approx((4.1, 3, 2), abs=1e-5)


@pytest.mark.parametrize("path", [
    [V(0, 0, 0), V(4, 0, 0), V(4, 3, 0), V(0, 3, 0)],     # anticlockwise
    [V(0, 0, 0), V(0, 3, 0), V(4, 3, 0), V(4, 0, 0)],     # clockwise
])
def test_a_closed_wall_joins_up_and_faces_out(path):
    g = motor.build_wall(rect(), path, closed=True)
    assert closed_solid(g.mesh)
    assert volume(g.mesh) == pytest.approx(14 * 0.2 * 2, abs=1e-4)


def test_a_wall_up_a_slope_keeps_its_true_section():
    g = motor.build_wall(rect(0.1, 0.1), [V(0, 0, 0), V(3, 0, 4)],
                         section="normal")
    assert volume(g.mesh) == pytest.approx(5 * 0.01, abs=1e-5)


def test_turning_straight_back_makes_nothing():
    assert motor.build_wall(rect(), [V(0, 0, 0), V(4, 0, 0), V(1, 0, 0)]) is None


def test_a_face_drawn_on_the_ground_reads_as_drawn():
    m = Mesh()
    f = m.add_face([V(5, 5, 0), V(5.3, 5, 0), V(5.3, 6, 0), V(5, 6, 0)])
    f.attrs["color"] = (1.0, 0.0, 0.0, 1.0)
    loops, attrs = motor.profile_from_face(f)
    us, vs = zip(*loops[0])
    assert (max(us) - min(us), max(vs) - min(vs)) == pytest.approx((0.3, 1.0))
    g = motor.build_wall(motor.align_profile(loops), [V(0, 0, 0), V(2, 0, 0)],
                         attrs=attrs)
    assert volume(g.mesh) == pytest.approx(2 * 0.3, abs=1e-4)
    assert all(face.attrs.get("color") for face in g.mesh.faces)


def test_a_standing_face_keeps_its_height():
    m = Mesh()
    f = m.add_face([V(0, 0, 0), V(0, 0.4, 0), V(0, 0.4, 0.9), V(0, 0, 0.9)])
    loops, _ = motor.profile_from_face(f)
    us, vs = zip(*loops[0])
    assert (max(us) - min(us), max(vs) - min(vs)) == pytest.approx((0.4, 0.9))


def test_the_wall_preview_draws():
    faces, lines = motor.wall_preview(rect(), [V(0, 0, 0), V(4, 0, 0),
                                               V(4, 3, 0)])
    assert len(faces) == 10 and lines


# ---- Where the copies go -----------------------------------------------------

def xs(spots):
    return [round(p.x(), 4) for p, _d in spots]


def test_fitted_reaches_both_ends_without_passing_the_distance():
    s = motor.stations([V(0, 0, 0), V(2.5, 0, 0)], spacing=1.0, fit=True)
    assert xs(s) == [0.0, 0.8333, 1.6667, 2.5]


def test_exact_leaves_the_rest_at_the_end():
    s = motor.stations([V(0, 0, 0), V(2.5, 0, 0)], spacing=1.0, fit=False)
    assert xs(s) == [0.0, 1.0, 2.0]
    s = motor.stations([V(0, 0, 0), V(3.0, 0, 0)], spacing=1.0, fit=False)
    assert xs(s) == [0.0, 1.0, 2.0, 3.0]


@pytest.mark.parametrize("fit", [True, False])
def test_one_copy_per_corner(fit):
    s = motor.stations([V(0, 0, 0), V(2, 0, 0), V(2, 2, 0)], spacing=1.0,
                       fit=fit)
    pts = [(round(p.x(), 4), round(p.y(), 4)) for p, _d in s]
    assert pts == [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)]


def test_exact_drops_a_copy_that_would_run_into_the_corner_one():
    s = motor.stations([V(0, 0, 0), V(2.05, 0, 0), V(2.05, 2, 0)], spacing=1.0,
                       fit=False, footprint=0.1)
    pts = [(round(p.x(), 4), round(p.y(), 4)) for p, _d in s]
    assert (2.0, 0.0) not in pts and (2.05, 0.0) in pts


def test_a_closed_path_has_no_double_copy():
    s = motor.stations([V(0, 0, 0), V(2, 0, 0), V(2, 2, 0), V(0, 2, 0)],
                       closed=True, spacing=1.0, first=False, last=False)
    assert len(s) == 8
    assert len({(round(p.x(), 3), round(p.y(), 3)) for p, _ in s}) == 8


def test_the_end_copies_can_be_left_out():
    s = motor.stations([V(0, 0, 0), V(3, 0, 0)], spacing=1.0, first=False,
                       last=False)
    assert xs(s) == [1.0, 2.0]


def test_upright_measures_in_plan_and_leaning_along_the_slope():
    path = [V(0, 0, 0), V(3, 0, 4)]
    up = motor.stations(path, spacing=1.0, fit=False, upright=True)
    lean = motor.stations(path, spacing=1.0, fit=False, upright=False)
    assert [round(p.z(), 4) for p, _ in up] == [0, 1.3333, 2.6667, 4]
    assert [round(p.z(), 4) for p, _ in lean] == [0, 0.8, 1.6, 2.4, 3.2, 4]


def test_a_tiny_spacing_is_capped():
    s = motor.stations([V(0, 0, 0), V(1000, 0, 0)], spacing=0.001)
    assert len(s) == motor.MAX_COPIES + 1


# ---- The object ---------------------------------------------------------------

def test_the_copies_turn_with_the_path_and_share_their_geometry():
    source = box(10, 10, 0, 0.4, 0.1, 1.0)          # long along its red axis
    piece = motor.Piece(source)
    spots = motor.stations([V(0, 0, 0), V(0, 2, 0)], spacing=1.0)
    group = motor.build_repeat(piece, piece.poses(spots))
    assert len(group.children) == 3
    assert len({id(c.mesh) for c in group.children}) == 1
    lo, hi = bounds(group)
    # Turned 90°: long along Y now, its base centre on the path.
    assert lo == pytest.approx((-0.05, -0.2, 0), abs=1e-5)
    assert hi == pytest.approx((0.05, 2.2, 1), abs=1e-5)
    # The object picked is left as it was.
    assert bounds(source)[0] == pytest.approx((10, 10, 0))
    assert source.xform is None


def test_a_turned_component_follows_its_own_red_axis():
    base = box(0, 0, 0, 0.4, 0.1, 1.0)
    base.xform = QMatrix4x4()
    base.xform.translate(5, 5, 0)
    base.xform.rotate(37, 0, 0, 1)
    piece = motor.Piece(base)
    assert piece.yaw == pytest.approx(37, abs=1e-4)
    assert piece.footprint() == pytest.approx(0.4, abs=1e-5)
    assert piece.footprint(90) == pytest.approx(0.1, abs=1e-5)
    group = motor.build_repeat(piece, [piece.pose(V(0, 0, 0), V(1, 0, 0))])
    lo, hi = bounds(group)
    assert lo == pytest.approx((-0.2, -0.05, 0), abs=1e-5)
    assert hi == pytest.approx((0.2, 0.05, 1), abs=1e-5)


def test_upright_and_leaning_on_a_slope():
    piece = motor.Piece(box(0, 0, 0, 0.1, 0.1, 1.0))
    d = V(3, 0, 4)
    upright = piece.pose(V(0, 0, 0), d, upright=True)
    lean = piece.pose(V(0, 0, 0), d, upright=False)
    top = V(0.05, 0.05, 1.0)
    assert upright.map(top).z() == pytest.approx(1.0, abs=1e-5)
    assert lean.map(top).z() == pytest.approx(0.6, abs=1e-5)
    assert lean.determinant() == pytest.approx(1.0, abs=1e-5)


def test_origin_as_the_point_on_the_path():
    piece = motor.Piece(box(1, 0, 0, 0.5, 0.5, 0.5))
    m = piece.pose(V(0, 0, 0), V(1, 0, 0), anchor="origin")
    assert m.map(V(1, 0, 0)).x() == pytest.approx(0.0, abs=1e-5)  # its corner


def test_many_copies_preview_as_boxes():
    piece = motor.Piece(box(0, 0, 0, 0.1, 0.1, 1.0))
    few = piece.preview([QMatrix4x4()] * 3)
    many = piece.preview([QMatrix4x4()] * 1000)
    assert len(few[0]) == 18 and not many[0] and len(many[1]) == 12000


# ---- In the window ------------------------------------------------------------

@pytest.fixture(autouse=True)
def _never_the_users_data():
    from core import autosave
    assert str(autosave.autosave_dir()).startswith(_HOME), autosave.autosave_dir()


@pytest.fixture
def window(monkeypatch):
    from PySide6.QtCore import QSettings
    from core import extensions
    from core.paths import app_root
    from views.extension_api import ExtensionApp
    from views.main_window import MainWindow
    QSettings().remove("livepath")
    monkeypatch.setattr(extensions, "plugin_dirs",
                        lambda: [app_root() / "plugins"])
    win = MainWindow()
    win.resize(1000, 700)
    win.show()
    _app.processEvents()
    app = ExtensionApp(win, "livepath")
    livepath.setup(app)
    panel = next(iter(win.findChildren(pd_panel.LivePathPanel)))
    yield win, panel
    win._saved_version = win.viewport.scene.version
    win.close()


def ctx(win, x, y, z=0.0, kind="on_face"):
    from core.snap import SnapResult
    p = V(x, y, z)
    return ToolContext(win.viewport, p, QPointF(0, 0), Qt.NoModifier,
                       SnapResult(p, kind, (0, 0, 0)))


def click(win, tool, x, y, z=0.0, kind="on_face"):
    tool.on_hover(ctx(win, x, y, z, kind))
    tool.on_click(ctx(win, x, y, z, kind))


def test_tracing_a_wall_is_one_group_and_one_undo(window):
    win, panel = window
    vp = win.viewport
    before = len(vp.scene.groups)
    panel.draw.click()
    tool = panel.tool
    assert vp.active_tool is tool
    click(win, tool, 0, 0)
    tool.on_hover(ctx(win, 3, 0))
    assert tool.preview_faces() and tool.rubber_band_lines()
    assert tool.value_label()[0]
    click(win, tool, 3, 0)
    click(win, tool, 3, 3)
    assert len(vp.scene.groups) == before          # nothing until finished
    assert tool.on_key(vp, int(Qt.Key_Return), Qt.NoModifier)
    assert len(vp.scene.groups) == before + 1
    assert vp.active_tool is tool and not tool.points
    vp.history.undo()
    assert len(vp.scene.groups) == before


def test_ctrl_z_backspace_and_escape_while_tracing(window):
    win, panel = window
    panel.draw.click()
    tool, vp = panel.tool, win.viewport
    for x, y in ((0, 0), (2, 0), (2, 2)):
        click(win, tool, x, y)
    undo_depth = len(vp.history.undo_stack)
    win._on_undo()
    assert len(tool.points) == 2 and len(vp.history.undo_stack) == undo_depth
    tool.on_key(vp, int(Qt.Key_Backspace), Qt.NoModifier)
    assert len(tool.points) == 1
    tool.on_cancel(vp)
    assert not tool.points


def test_typed_numbers(window):
    win, panel = window
    panel.draw.click()
    tool, vp, s = panel.tool, win.viewport, panel.settings
    assert tool.on_value(vp, (0.3, 2.7))          # before the first point
    assert (s.width, s.height) == (0.3, 2.7)
    assert panel.width_box.value() == pytest.approx(0.3)
    click(win, tool, 0, 0)
    tool.on_hover(ctx(win, 1, 0))
    assert tool.on_value(vp, 4.0)
    assert (tool.points[-1] - V(4, 0, 0)).length() < 1e-5
    assert tool.on_value(vp, (0.0, 2.0, 1.0))
    assert (tool.points[-1] - V(4, 2, 1)).length() < 1e-5


def test_closing_on_the_first_point_finishes(window):
    win, panel = window
    panel.draw.click()
    tool, vp = panel.tool, win.viewport
    before = len(vp.scene.groups)
    for x, y in ((0, 0), (4, 0), (4, 3), (0, 3)):
        click(win, tool, x, y)
    click(win, tool, 0, 0, kind="close")
    assert len(vp.scene.groups) == before + 1 and not tool.points
    assert vp.scene.groups[-1].ext["livepath"]["closed"]


def test_repeating_the_selected_object(window):
    win, panel = window
    vp = win.viewport
    post = box(10, 10, 0, 0.1, 0.1, 1.0)
    vp.scene.groups.append(post)
    panel.mode.buttons["repeat"].click()
    panel.draw.click()                             # nothing selected
    assert vp.active_tool is not panel.tool and panel.message.text()
    vp.scene.selection.clear()
    vp.scene.selection.add(post)
    panel.draw.click()
    tool = panel.tool
    assert vp.active_tool is tool and panel.settings.piece.name == "Post"
    tool.on_hover(ctx(win, 0, 0))
    assert tool.preview_faces()                    # the object on the cursor
    before = len(vp.scene.groups)
    click(win, tool, 0, 0)
    click(win, tool, 4, 0)
    tool.on_double_click(ctx(win, 4, 0))
    assert len(vp.scene.groups) == before + 1
    made = vp.scene.groups[-1]
    assert len(made.children) == 5
    # The trace is left selected; drawing again must keep the post.
    panel.stop()
    panel.draw.click()
    assert panel.settings.piece.name == "Post"


def test_the_igz_keeps_the_result(window, tmp_path):
    from core.scene import Scene
    from formats import igz
    win, panel = window
    vp = win.viewport
    piece = motor.Piece(box(0, 0, 0, 0.1, 0.1, 1.0))
    spots = motor.stations([V(0, 0, 0), V(3, 0, 0)], spacing=1.0)
    vp.scene.groups.append(motor.build_repeat(piece, piece.poses(spots)))
    path = tmp_path / "a.igz"
    igz.save_scene(vp.scene, path)
    back = Scene()
    igz.load_into(back, path)
    g = back.groups[-1]
    assert len(g.children) == 4
    assert len({id(c.mesh) for c in g.children}) == 1


def test_leaving_the_tool_lifts_the_button(window):
    win, panel = window
    panel.draw.click()
    assert panel.draw.isChecked()
    win._activate_tool("line")
    assert not panel.draw.isChecked()


def test_real_keys_through_the_view(window):
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QKeyEvent
    win, panel = window
    panel.draw.click()
    tool, vp, s = panel.tool, win.viewport, panel.settings

    def key(k, text="", release=False):
        ev = QKeyEvent(QEvent.KeyRelease if release else QEvent.KeyPress, k,
                       Qt.NoModifier, text)
        (vp.keyReleaseEvent if release else vp.keyPressEvent)(ev)

    key(Qt.Key_Control)
    key(Qt.Key_Control, release=True)
    assert s.align == "right"                       # Ctrl cycles the side
    click(win, tool, 0, 0)
    tool.on_hover(ctx(win, 1, 0))
    for k, t in ((Qt.Key_2, "2"), (Qt.Key_Period, "."), (Qt.Key_5, "5")):
        key(k, t)
    key(Qt.Key_Return, "\r")                        # a typed length
    assert len(tool.points) == 2
    assert (tool.points[-1] - V(2.5, 0, 0)).length() < 1e-5
    key(Qt.Key_Backspace, "\b")
    assert len(tool.points) == 1
    click(win, tool, 3, 0)
    before = len(vp.scene.groups)
    key(Qt.Key_Return, "\r")                        # Enter alone finishes
    assert len(vp.scene.groups) == before + 1


# ---- The origin ------------------------------------------------------------------

def anchor_of(group):
    a = motor.Piece(group).anchor("origin")
    return (round(a.x(), 4), round(a.y(), 4), round(a.z(), 4))


@pytest.mark.parametrize("component", [False, True])
def test_the_origin_of_a_group_made_and_moved_in_ingetrazo(component):
    """Made and moved with IngeTrazo's own commands, away from the drawing's
    origin: «Origin» is the object's corner either way."""
    from core import history
    from core.scene import Scene
    scene = Scene()
    face = scene.mesh.add_face([V(10, 20, 0), V(11, 20, 0), V(11, 21, 0),
                                V(10, 21, 0)])
    cmd = history.MakeGroupCommand([face], [], component=component)
    cmd.do(scene)
    assert anchor_of(cmd.group) == (10, 20, 0)
    history.MoveGroupCommand(cmd.group, V(2, 0, 0)).do(scene)
    assert anchor_of(cmd.group) == (12, 20, 0)


def test_an_origin_set_by_the_object_is_kept():
    group = box(10, 10, 0, 1, 1, 1)
    group.axes = QMatrix4x4()
    group.axes.translate(10.5, 10.5, 0)
    assert anchor_of(group) == (10.5, 10.5, 0)


def test_a_components_origin_is_kept_wherever_it_is():
    group = box(10, 10, 0, 1, 1, 1)
    group.xform = QMatrix4x4()                    # origin: the drawing's
    assert anchor_of(group) == (0, 0, 0)


def test_the_corner_follows_the_objects_own_axes():
    group = box(10, 10, 0, 0.4, 0.1, 1)
    group.axes = QMatrix4x4()
    group.axes.rotate(90, 0, 0, 1)                # its red axis is world Y
    piece = motor.Piece(group)
    m = piece.pose(V(0, 0, 0), V(0, 1, 0), anchor="origin")
    made = motor.build_repeat(piece, [m])
    lo, hi = bounds(made)
    assert lo[1] == pytest.approx(0, abs=1e-5)    # starts at the point
    assert (hi - lo)[1] == pytest.approx(0.1, abs=1e-5)
