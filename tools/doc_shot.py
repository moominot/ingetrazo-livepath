# SPDX-License-Identifier: GPL-3.0-or-later
"""The documentation's picture: a wall and a balustrade made with LiveLine,
in a real IngeTrazo window with the panel beside them. Nothing is shown on
screen, and the settings and data go to a throwaway folder.

    uv run --no-project --with pyside6 --with numpy python tools/doc_shot.py <IngeTrazo source> <picture.png>
"""
import math
import os
import sys
import tempfile
from pathlib import Path

home = tempfile.mkdtemp(prefix="liveline-shot-")
os.environ["APPDATA"] = os.environ["XDG_DATA_HOME"] = home
sys.path.insert(0, sys.argv[1])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
out = str(Path(sys.argv[2]).resolve())

from PySide6.QtCore import (QCoreApplication, QPointF, QSettings, Qt,  # noqa: E402
                            QTimer)
from PySide6.QtGui import QSurfaceFormat, QVector3D as V  # noqa: E402
from PySide6.QtWidgets import QApplication, QDockWidget  # noqa: E402

QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, home)
fmt = QSurfaceFormat()
fmt.setVersion(3, 3)
fmt.setProfile(QSurfaceFormat.CoreProfile)
fmt.setDepthBufferSize(24)
fmt.setStencilBufferSize(8)
fmt.setSamples(8)
QSurfaceFormat.setDefaultFormat(fmt)
app = QApplication([])
QCoreApplication.setOrganizationName("liveline-shot")
QCoreApplication.setApplicationName("liveline-shot")

from core import extensions, i18n  # noqa: E402
from views.theme import apply_theme  # noqa: E402
from core.paths import app_root  # noqa: E402

for name in ("set_language", "load_language", "install"):
    if hasattr(i18n, name):
        getattr(i18n, name)("ca")
        break

from core.group import Group  # noqa: E402
from core.mesh import Mesh  # noqa: E402
from views.extension_api import ExtensionApp  # noqa: E402
from views.main_window import MainWindow  # noqa: E402

import liveline  # noqa: E402
from liveline import motor, panel as ll_panel, texts  # noqa: E402

extensions.plugin_dirs = lambda: [app_root() / "plugins"]
apply_theme(app, "light")
win = MainWindow()
win.setAttribute(Qt.WA_DontShowOnScreen)
win.resize(1400, 820)
win.show()
for _ in range(30):
    app.processEvents()
ext = ExtensionApp(win, "liveline")
liveline.setup(ext)
texts.LANGUAGE = lambda: "ca"
for dock in win.findChildren(QDockWidget):
    if dock.objectName() == "extension_liveline":
        liveline_dock = dock
panel = win.findChildren(ll_panel.LiveLinePanel)[0]

vp = win.viewport
scene = vp.scene
scene.groups[:] = []                       # the scale figure goes


def paint(group, color):
    for g in [group] + list(group.children):
        for f in g.mesh.faces:
            f.attrs["color"] = color


def lathe(profile, sides=20):
    """A turned baluster: ``profile`` is ``[(radius, z), ...]``."""
    mesh = Mesh()
    rings = [[V(r * math.cos(math.tau * i / sides),
                r * math.sin(math.tau * i / sides), z) for i in range(sides)]
             for r, z in profile]
    for low, high in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            mesh.add_face([low[i], low[j], high[j], high[i]])
    mesh.add_face(list(reversed(rings[0])))
    mesh.add_face(rings[-1])
    for e in mesh.edges:
        if len(e.faces) == 2:
            a, b = (f.normal().normalized() for f in e.faces)
            if V.dotProduct(a, b) > 0.5:
                e.soft = True
    return Group(mesh, name="Balustre")


# The wall: two straight stretches and an arc.
wall_spans = [
    motor.Line(V(-4.2, 0.4, 0), V(-4.2, 3.2, 0)),
    motor.Line(V(-4.2, 3.2, 0), V(0.6, 3.2, 0)),
    motor.arc_or_line(V(0.6, 3.2, 0), V(2.9, 2.35, 0), V(3.9, 0.2, 0))]
wall = motor.build_wall(motor.align_profile(
    motor.rectangle_profile(0.25, 2.4)), motor.polyline(wall_spans),
    name="Mur", smooth=motor.arc_joints(wall_spans))
paint(wall, (0.90, 0.86, 0.78, 1.0))
scene.groups.append(wall)


# The balustrade: plinth and handrail (wall mode), balusters (repeat mode),
# all along the same path.
def rail_spans(z):
    return [motor.Line(V(-3.2, -2.0, z), V(0.2, -2.0, z)),
            motor.arc_or_line(V(0.2, -2.0, z), V(2.6, -1.45, z),
                              V(4.2, -0.1, z))]


for z, width, height, label in ((0.0, 0.22, 0.12, "Sòcol"),
                                (0.92, 0.18, 0.08, "Passamà")):
    rail = motor.build_wall(
        motor.align_profile(motor.rectangle_profile(width, height)),
        motor.polyline(rail_spans(z)), name=label,
        smooth=motor.arc_joints(rail_spans(z)))
    paint(rail, (0.78, 0.74, 0.68, 1.0))
    scene.groups.append(rail)

baluster = lathe([(0.065, 0.0), (0.065, 0.05), (0.035, 0.08), (0.045, 0.14),
                  (0.075, 0.26), (0.062, 0.36), (0.032, 0.54), (0.028, 0.66),
                  (0.050, 0.72), (0.036, 0.75), (0.062, 0.77), (0.062, 0.80)])
paint(baluster, (0.93, 0.91, 0.86, 1.0))
piece = motor.Piece(baluster)
spots = motor.stations(rail_spans(0.12), spacing=0.28)
balusters = motor.build_repeat(piece, piece.poses(spots), name="Balustrada")
scene.groups.append(balusters)
scene.selection.clear()
scene.version += 1
vp.notify_scene_changed()

# The panel as it was used for the balustrade.
s = panel.settings
s.piece, s.mode, s.spacing, s.fit, s.upright = piece, "repeat", 0.28, True, True
panel.refresh()
ext.show_panel(liveline_dock)
win.resizeDocks([liveline_dock], [280], Qt.Horizontal)

cam = vp.camera
cam.target = V(0.1, 0.3, 0.8)
cam.yaw = math.radians(-104)
cam.pitch = math.radians(24)
cam.distance = 9.6


def shoot():
    vp.update()
    for _ in range(40):
        app.processEvents()
    image = win.grab()
    print("saved", image.save(out), image.width(), "x", image.height())
    win._saved_version = vp.scene.version
    app.quit()


QTimer.singleShot(2500, shoot)
app.exec()
