"""The panel's width and pictures, with the system's real fonts and nothing
on screen. Run: python tests/panel_shots.py <IngeTrazo source> <folder>"""
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QCoreApplication, Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])
QCoreApplication.setOrganizationName("liveline-tests")
QCoreApplication.setApplicationName("liveline-tests")

from liveline import panel as pd, texts  # noqa: E402

texts.LANGUAGE = lambda: "ca"
from PySide6.QtGui import QColor  # noqa: E402
from views import theme  # noqa: E402

# No theme is loaded here: give the icons the light theme's ink.
theme.icon_ink = lambda: QColor(theme.ICON_INKS[theme.LIGHT])
out = Path(sys.argv[2])
panel = pd.LiveLinePanel(None)


class _NoView:
    def update(self):
        pass
    active_tool = None


panel.app = type("App", (), {"viewport": _NoView()})()
panel.setAttribute(Qt.WA_DontShowOnScreen)
panel.show()
worst = 0
for name, mode, source in (("mur", "wall", "rect"), ("cara", "wall", "face"),
                           ("repeticio", "repeat", "rect")):
    panel.settings.mode, panel.settings.source = mode, source
    panel.refresh()
    for width in (260, 240):
        panel.resize(width, 640)
        app.processEvents()
        need = panel.widget().minimumSizeHint().width()
        worst = max(worst, need)
        panel.grab().save(str(out / f"panel_{name}_{width}.png"))
print("width needed:", worst)
