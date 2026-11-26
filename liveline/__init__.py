# SPDX-License-Identifier: GPL-3.0-or-later
"""IngeTrazo LiveLine: trace a path with a pencil and see, as you
go, a wall along it or copies of an object.

An extension for IngeTrazo (setup(app), docs/plugins.md).

Install: copy the ``liveline`` folder into IngeTrazo's plugins folder
(Extensions ▸ Open plugins folder) and restart IngeTrazo.
"""
from __future__ import annotations

__version__ = "0.3.2"


def _language() -> str:
    from core.i18n import current_language
    return current_language()


def setup(app) -> None:
    from . import icons, texts
    texts.LANGUAGE = _language
    from .panel import LiveLinePanel
    panel = LiveLinePanel(app)
    dock = app.add_panel("LiveLine", panel,
                         **icons.panel_icon(app, "liveline"))
    app.add_menu_action(
        "LiveLine…", lambda: app.show_panel(dock),
        tip=texts.tr("Show the tab: walls and repeated objects along a traced "
                     "path."))
