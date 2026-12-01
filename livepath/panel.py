# SPDX-License-Identifier: GPL-3.0-or-later
"""The «LivePath» tab: what the pencil draws with."""
from __future__ import annotations

import json

from PySide6.QtCore import QSettings, QSize, Qt
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QDoubleSpinBox,
                               QFormLayout, QHBoxLayout, QLabel, QScrollArea,
                               QSizePolicy, QToolButton, QVBoxLayout, QWidget)

from . import icons, motor, wheel_guard
from .texts import tr
from .tool import LivePathTool
from .ui import Card, CentredButton, flat_style

_STORE = "livepath/settings"
ALIGNS = ("left", "center", "right")
_ALIGN_NAMES = {"left": "Left", "center": "Centre", "right": "Right"}


class Settings:
    """The live values the tool draws with. All lengths in metres."""

    SAVED = ("mode", "source", "width", "height", "align", "section",
             "face_loops",
             "face_attrs", "anchor", "turn", "spacing", "fit", "upright",
             "first", "last")

    def __init__(self) -> None:
        self.mode = "wall"                # "wall" | "repeat"
        self.source = "rect"              # "rect" | "face"
        self.width = 0.15
        self.height = 2.5
        self.align = "center"
        self.section = "upright"          # "upright" | "normal"
        self.face_loops = None
        self.face_attrs = None
        self.piece = None                 # motor.Piece, this session only
        self.anchor = "base"
        self.turn = 0.0
        self.spacing = 1.0
        self.fit = True
        self.upright = True
        self.first = True
        self.last = True
        self.on_change = None

    # ---- Kept between sessions ---------------------------------------------
    def load(self) -> None:
        try:
            data = json.loads(str(QSettings().value(_STORE, "") or "{}"))
        except (TypeError, ValueError):
            return
        for key in self.SAVED:
            if key in data:
                setattr(self, key, data[key])

    def save(self) -> None:
        QSettings().setValue(_STORE, json.dumps(
            {k: getattr(self, k) for k in self.SAVED}))

    def changed(self) -> None:
        if self.on_change is not None:
            self.on_change()

    # ---- What the tool asks ------------------------------------------------
    def loops(self) -> list:
        if self.source == "face" and self.face_loops:
            return motor.align_profile(self.face_loops, self.align)
        return motor.align_profile(
            motor.rectangle_profile(self.width, self.height), self.align)

    def attrs(self):
        return self.face_attrs if self.source == "face" else None

    def stations(self, spans, closed) -> list:
        return motor.stations(spans, closed, self.spacing, self.fit,
                              self.upright, self.piece.footprint(self.turn),
                              self.first, self.last)

    def problem(self) -> str:
        """Why nothing can be drawn yet («» when it can)."""
        if self.mode == "repeat":
            return "" if self.piece is not None \
                else tr("Select one group or component first.")
        if self.source == "face" and not self.face_loops:
            return tr("Select one face first.")
        return ""

    def failure(self, spans, closed) -> str:
        if self.mode == "repeat":
            n = len(self.stations(spans, closed))
            if n > motor.MAX_COPIES:
                return tr("More than {n} copies: make the distance longer or "
                          "the path shorter.", n=motor.MAX_COPIES)
            if n == 0:
                return tr("No copy fits on that path.")
        return tr("That path cannot be made: it turns straight back on itself.")

    def cycle(self) -> None:
        """Ctrl while tracing: the wall's side, or the copies turned 90°."""
        if self.mode == "wall":
            self.align = ALIGNS[(ALIGNS.index(self.align) + 1) % 3]
        else:
            self.turn = (self.turn + 90.0) % 360.0
        self.changed()

    def cycle_name(self) -> str:
        return tr("change the side" if self.mode == "wall" else "turn 90°")

    def cycle_text(self) -> str:
        if self.mode == "wall":
            return tr("The traced line runs along: {side}",
                      side=tr(_ALIGN_NAMES[self.align]))
        return tr("Turn: {deg}°", deg=f"{self.turn:g}")

    def typed(self, value) -> bool:
        """A number typed before the first point: the spacing, or the wall's
        thickness (``0.2``) or thickness and height (``0.2;2.7``)."""
        nums = value if isinstance(value, tuple) else (value,)
        if not all(isinstance(v, (int, float)) and v > 0 for v in nums):
            return False
        if self.mode == "repeat" and len(nums) == 1:
            self.spacing = float(nums[0])
        elif (self.mode == "wall" and self.source == "rect"
                and len(nums) in (1, 2)):
            self.width = float(nums[0])
            if len(nums) == 2:
                self.height = float(nums[1])
        else:
            return False
        self.changed()
        return True


# ---- Widgets ------------------------------------------------------------------

def _length_box(minimum=0.001, maximum=1000.0):
    try:
        from views.length_field import LengthSpinBox
        box = LengthSpinBox(minimum=minimum, maximum=maximum)
    except ImportError:
        box = QDoubleSpinBox()
        box.setDecimals(3)
        box.setRange(minimum, maximum)
        box.setSuffix(" m")
    box.setKeyboardTracking(False)
    return box


def _button(text, icon_key, tip="", above=False, checkable=False):
    b = QToolButton() if above else CentredButton()
    b.setText(text)
    b.setIcon(icons.icon(icon_key))
    b.setToolTip(tip)
    b.setCheckable(checkable)
    b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    if above:                              # side by side: icon over the words
        b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        b.setIconSize(QSize(22, 22))
        b.setMinimumHeight(46)
        font = b.font()
        font.setPixelSize(10)
        b.setFont(font)
    else:
        b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        b.setIconSize(QSize(18, 18))
        b.setMinimumHeight(28)
    return b


def _caption(text=""):
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class Choice(QWidget):
    """Two or three side-by-side buttons, one of them on."""

    def __init__(self, options, on_pick, parent=None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        self.group = QButtonGroup(self)
        self.buttons: dict = {}
        for value, text, icon_key, tip in options:
            b = _button(text, icon_key, tip, above=True, checkable=True)
            self.group.addButton(b)
            row.addWidget(b, 1)
            self.buttons[value] = b
            b.clicked.connect(lambda _c=False, v=value: on_pick(v))

    def set(self, value) -> None:
        if value in self.buttons:
            self.buttons[value].setChecked(True)


class LivePathPanel(QScrollArea):
    def __init__(self, app) -> None:
        super().__init__()
        self.app = app
        self.settings = Settings()
        self.settings.load()
        self.settings.on_change = self._settings_changed
        self.tool = LivePathTool(self.settings, self._tool_state)
        self._loading = False
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        page = QWidget()
        page.setStyleSheet(flat_style())
        self.setWidget(page)
        lay = QVBoxLayout(page)
        lay.setContentsMargins(6, 8, 6, 6)
        lay.setSpacing(6)

        self.mode = Choice([
            ("wall", tr("Wall"), "wall", tr("Sweep a profile along the path")),
            ("repeat", tr("Repeat"), "repeat",
             tr("Copies of an object along the path"))],
            lambda v: self._set("mode", v))
        lay.addWidget(self.mode)
        self._build_profile(lay)
        self._build_object(lay)
        self._build_spacing(lay)

        self.draw = CentredButton()
        self.draw.setText(tr("Draw"))
        self.draw.setIcon(icons.icon("livepath"))
        self.draw.setIconSize(QSize(22, 22))
        self.draw.setMinimumHeight(42)
        self.draw.setCheckable(True)
        self.draw.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.draw.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.draw.clicked.connect(
            lambda on: self.start() if on else self.stop())
        lay.addWidget(self.draw)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setStyleSheet("color: palette(mid);")
        lay.addWidget(self.message)
        lay.addStretch(1)
        wheel_guard.watch(self)
        self.refresh()

    # ---- The cards -------------------------------------------------------------
    def _build_profile(self, lay) -> None:
        card = self.profile_card = Card(tr("Profile"), "profile",
                                        icon="face", kind="column")
        box = card.body_layout
        self.source = Choice([
            ("rect", tr("Rectangle"), "rect", ""),
            ("face", tr("Face"), "face", "")],
            lambda v: self._set("source", v))
        box.addWidget(self.source)
        self.rect_rows = QWidget()
        form = QFormLayout(self.rect_rows)
        form.setContentsMargins(0, 0, 0, 0)
        self.width_box = _length_box()
        self.height_box = _length_box()
        self.width_box.valueChanged.connect(lambda v: self._set("width", v))
        self.height_box.valueChanged.connect(lambda v: self._set("height", v))
        form.addRow(tr("Thickness"), self.width_box)
        form.addRow(tr("Height"), self.height_box)
        box.addWidget(self.rect_rows)
        self.face_rows = QWidget()
        col = QVBoxLayout(self.face_rows)
        col.setContentsMargins(0, 0, 0, 0)
        take = _button(tr("Take the selected face"), "take")
        take.clicked.connect(lambda _c=False: self.take_face(complain=True))
        col.addWidget(take)
        self.face_label = _caption()
        col.addWidget(self.face_label)
        box.addWidget(self.face_rows)
        box.addWidget(_caption(tr("The traced line runs along")))
        self.align = Choice([
            ("left", tr("Left"), "side_left", ""),
            ("center", tr("Centre"), "side_centre", ""),
            ("right", tr("Right"), "side_right", "")],
            lambda v: self._set("align", v))
        box.addWidget(self.align)
        box.addWidget(_caption(tr("The profile stays")))
        self.section = Choice([
            ("upright", tr("Vertical"), "upright", tr(
                "The profile stays in vertical planes: on a slope its height "
                "is measured plumb and its ends are cut plumb.")),
            ("normal", tr("Perpendicular"), "leaning", tr(
                "The profile stays square to the path: on a slope it leans "
                "with it."))],
            lambda v: self._set("section", v))
        box.addWidget(self.section)
        lay.addWidget(card)

    def _build_object(self, lay) -> None:
        card = self.object_card = Card(tr("Object"), "object", icon="object",
                                       kind="column")
        box = card.body_layout
        take = _button(tr("Take the selected object"), "take")
        take.clicked.connect(lambda _c=False: self.take_object(complain=True))
        box.addWidget(take)
        self.object_label = _caption()
        box.addWidget(self.object_label)
        box.addWidget(_caption(tr("Point on the path")))
        self.anchor = Choice([
            ("base", tr("Base centre"), "anchor_base", ""),
            ("origin", tr("Origin"), "anchor_origin", tr(
                "The object's own origin. A group that has none uses its "
                "lowest corner."))],
            lambda v: self._set("anchor", v))
        box.addWidget(self.anchor)
        row = QFormLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.turn_box = QDoubleSpinBox()
        self.turn_box.setRange(0.0, 359.99)
        self.turn_box.setDecimals(1)
        self.turn_box.setSingleStep(90.0)
        self.turn_box.setWrapping(True)
        self.turn_box.setSuffix("°")
        self.turn_box.setKeyboardTracking(False)
        self.turn_box.setToolTip(tr(
            "Turns each copy. 0° = the object's red axis follows the path."))
        self.turn_box.valueChanged.connect(lambda v: self._set("turn", v))
        row.addRow(tr("Turn"), self.turn_box)
        box.addLayout(row)
        lay.addWidget(card)

    def _build_spacing(self, lay) -> None:
        card = self.spacing_card = Card(tr("Spacing"), "spacing",
                                        icon="spacing", kind="column")
        box = card.body_layout
        row = QFormLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.spacing_box = _length_box()
        self.spacing_box.setToolTip(tr(
            "From the axis of one copy to the next."))
        self.spacing_box.valueChanged.connect(
            lambda v: self._set("spacing", v))
        row.addRow(tr("Distance"), self.spacing_box)
        box.addLayout(row)
        self.fit = Choice([
            (True, tr("Fitted"), "fit", tr(
                "Copies reach both ends of each segment, evenly, never "
                "further apart than the distance.")),
            (False, tr("Exact"), "exact", tr(
                "Copies are exactly the distance apart; what is left over "
                "stays at the end of each segment."))],
            lambda v: self._set("fit", v))
        box.addWidget(self.fit)
        self.upright = Choice([
            (True, tr("Upright"), "upright", tr(
                "Copies stay upright on slopes; the distance is measured in "
                "plan.")),
            (False, tr("Leaning"), "leaning", tr(
                "Copies lean with the slope; the distance is measured along "
                "it."))],
            lambda v: self._set("upright", v))
        box.addWidget(self.upright)
        self.first = QCheckBox(tr("Copy at the start"))
        self.last = QCheckBox(tr("Copy at the end"))
        self.first.toggled.connect(lambda v: self._set("first", v))
        self.last.toggled.connect(lambda v: self._set("last", v))
        box.addWidget(self.first)
        box.addWidget(self.last)
        lay.addWidget(card)

    # ---- Values <-> widgets ------------------------------------------------------
    def _set(self, key, value) -> None:
        if self._loading:
            return
        setattr(self.settings, key, value)
        self.message.clear()
        self.settings.changed()

    def _settings_changed(self) -> None:
        self.settings.save()
        self.tool.invalidate()
        self.refresh()
        vp = self.app.viewport
        vp.update()
        if vp.active_tool is self.tool:
            self.tool.refresh_hint(vp)

    def refresh(self) -> None:
        s = self.settings
        self._loading = True
        try:
            self.mode.set(s.mode)
            self.source.set(s.source)
            self.align.set(s.align)
            self.section.set(s.section)
            self.anchor.set(s.anchor)
            self.fit.set(bool(s.fit))
            self.upright.set(bool(s.upright))
            for box, value in ((self.width_box, s.width),
                               (self.height_box, s.height),
                               (self.spacing_box, s.spacing),
                               (self.turn_box, s.turn)):
                if abs(box.value() - value) > 1e-9:
                    box.setValue(value)
            self.first.setChecked(bool(s.first))
            self.last.setChecked(bool(s.last))
            wall = s.mode == "wall"
            self.profile_card.setVisible(wall)
            self.object_card.setVisible(not wall)
            self.spacing_card.setVisible(not wall)
            self.rect_rows.setVisible(s.source == "rect")
            self.face_rows.setVisible(s.source == "face")
            self.face_label.setText(self._face_text())
            self.object_label.setText(
                s.piece.name if s.piece is not None else tr("No object taken"))
        finally:
            self._loading = False

    def _face_text(self) -> str:
        loops = self.settings.face_loops
        if not loops:
            return tr("No face taken")
        from core.units import fmt_len
        us = [u for u, _v in loops[0]]
        vs = [v for _u, v in loops[0]]
        return tr("Face of {w} × {h}", w=fmt_len(max(us) - min(us)),
                  h=fmt_len(max(vs) - min(vs)))

    # ---- Taking from the selection -------------------------------------------------
    def _selection(self, kind) -> list:
        return [e for e in self.app.scene.selection if isinstance(e, kind)]

    def take_face(self, complain=False) -> bool:
        from core.mesh import Face
        faces = self._selection(Face)
        if len(faces) != 1:
            if complain:
                self.message.setText(tr("Select one face first."))
            return False
        loops, attrs = motor.profile_from_face(faces[0])
        self.settings.face_loops = [[[u, v] for u, v in lp] for lp in loops]
        self.settings.face_attrs = _json_safe(attrs)
        self._set("source", "face")
        return True

    def take_object(self, complain=False) -> bool:
        from core.group import Group
        # What this extension drew is left out: a trace just finished stays
        # selected, and Draw must not take it as the next object.
        groups = [g for g in self._selection(Group)
                  if motor.KEY not in (g.ext or {})]
        if len(groups) != 1:
            if complain:
                self.message.setText(tr("Select one group or component first."))
            return False
        try:
            self.settings.piece = motor.Piece(groups[0])
        except ValueError:
            self.message.setText(tr("That object has no geometry."))
            return False
        self.message.clear()
        self.settings.changed()
        return True

    # ---- The pencil ------------------------------------------------------------
    def start(self) -> None:
        s = self.settings
        if s.mode == "repeat":
            self.take_object()
        elif s.source == "face":
            self.take_face()
        problem = s.problem()
        if problem:
            self.message.setText(problem)
            self.draw.setChecked(False)
            return
        self.message.setText(tr(
            "Click point after point in the view. L = line, A = arc."))
        vp = self.app.viewport
        vp.set_active_tool(self.tool)
        self.draw.setChecked(True)
        self.tool.refresh_hint(vp)
        vp.setFocus()

    def stop(self) -> None:
        vp = self.app.viewport
        if vp.active_tool is not self.tool:
            self.draw.setChecked(False)
            return
        go = getattr(self.app.window, "_activate_tool", None)
        if callable(go):
            go("select")
        else:
            vp.set_active_tool(None)

    def _tool_state(self, active: bool) -> None:
        self.draw.setChecked(active)
        if not active:
            self.message.clear()


def _json_safe(value):
    try:
        return json.loads(json.dumps(value))
    except (TypeError, ValueError):
        return None
