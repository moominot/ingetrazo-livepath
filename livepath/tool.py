# SPDX-License-Identifier: GPL-3.0-or-later
"""The pencil: click point after point and see, as you go, what the path
makes. Nothing enters the model until the trace is finished — one group,
one undo step."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QVector3D

from core.history import InsertGroupCommand
from tools.base import Tool, ToolContext

from . import motor
from .texts import tr


class LivePathTool(Tool):
    name = "LivePath"
    vcb_label = "Length"
    axis_source = True
    axis_source_empty_only = True
    wireframe_color = (0.13, 0.17, 0.23, 1.0)
    wireframe_depth_tested = True

    @property
    def description(self) -> str:
        return tr("Draw a path and get a wall along it, or copies of an object.")

    def __init__(self, settings, on_state=None) -> None:
        #: The panel's live values (see ``panel.Settings``).
        self.settings = settings
        self.on_state = on_state
        #: "line" or "arc": what the next clicks draw (keys L and A).
        self.draw_kind = "line"
        #: Segments typed for the arcs («12s»); ``None`` = by their angle.
        self.arc_segments = None
        self._reset()
        self.hover_point = None

    @property
    def points(self) -> list:
        """The first point and the end of every span: what was clicked, but
        for the arcs' passing points."""
        if self.first_point is None:
            return []
        return [self.first_point] + [s.b for s in self.spans]

    def _reset(self) -> None:
        self.first_point = None
        self.spans: list = []
        #: The arc's passing point, clicked and waiting for its end.
        self.through = None
        self.start_point = None
        self.chain_first_point = None
        self.chain_vertices: list = []
        self.work_plane = None
        #: Which way the last segment went: what a typed length follows when
        #: the cursor still sits on the last point.
        self._heading = None
        self._cache = None

    # As the Line tool, the axes pull the point — of a straight span only:
    # a magnet would bend an arc.
    @property
    def magnetic_axis_deg(self):
        return 3.0 if self.draw_kind == "line" else None

    @property
    def screen_axis_px(self):
        return 9.0 if self.draw_kind == "line" else None

    # ---- Lifecycle -----------------------------------------------------------
    def on_activate(self, viewport) -> None:
        self.draw_kind = "line"
        self._reset()
        self.hover_point = None
        self._tell(True)

    def on_deactivate(self, viewport) -> None:
        self._reset()
        self.hover_point = None
        self._tell(False)

    def _tell(self, active: bool) -> None:
        if self.on_state is not None:
            self.on_state(active)

    def invalidate(self) -> None:
        """The panel's values changed: the preview is stale."""
        self._cache = None

    # ---- The points ------------------------------------------------------------
    def _sync(self) -> None:
        points = self.points
        self.start_point = points[-1] if points else None
        self.chain_first_point = points[0] if points else None
        self.chain_vertices = points
        if not points:
            self.work_plane = None
        self._cache = None

    def _span_to(self, end):
        """The span from the last point to ``end``, as things stand."""
        start = self.points[-1]
        if self.through is not None:
            return motor.arc_or_line(start, self.through, end,
                                     self.arc_segments)
        return motor.Line(start, end)

    def add_point(self, viewport, point) -> None:
        points = self.points
        last = self.through if self.through is not None else (
            points[-1] if points else None)
        if last is not None and (point - last).length() < 1e-5:
            return
        if not points:
            # Level with the first point, whatever it was clicked on; a snap
            # to a higher or lower point still takes the path there.
            self.work_plane = (QVector3D(point), QVector3D(0.0, 0.0, 1.0))
            self.first_point = QVector3D(point)
        elif self.draw_kind == "arc" and self.through is None:
            self.through = QVector3D(point)
        else:
            if (point - points[-1]).length() < 1e-5:
                return
            self.spans.append(self._span_to(QVector3D(point)))
            self.through = None
        if points:
            ahead = QVector3D(point) - points[-1]
            if ahead.length() > 1e-9:
                self._heading = ahead.normalized()
        self._sync()
        viewport.update()

    def set_kind(self, viewport, kind: str) -> None:
        if kind == self.draw_kind:
            return
        self.draw_kind = kind
        self.through = None
        self._cache = None
        viewport.flash_status(self._kind_hint(), 3500)
        self.refresh_hint(viewport)
        viewport.update()

    def _kind_hint(self) -> str:
        if self.draw_kind == "line":
            return tr("Line")
        if not self.points:
            return tr("Arc: click its start, a point it passes through, and "
                      "its end")
        return tr("Arc: click a point it passes through, then its end")

    def _closes(self, point) -> bool:
        """Whether a span ending at ``point`` closes the path."""
        if not self.spans and self.through is None:
            return False
        if self.draw_kind == "arc" and self.through is None:
            return False                     # that would be the passing point
        first = self.points[0]
        if (point - first).length() >= 1e-4:
            return False
        if (self.points[-1] - first).length() < 1e-5:
            return False                     # already there
        return len(motor.polyline(self.spans + [self._span_to(first)])) >= 4

    def _close(self, viewport) -> None:
        self.spans.append(self._span_to(self.points[0]))
        self.through = None
        self._sync()
        self.finish(viewport, closed=True)

    def on_click(self, ctx: ToolContext) -> None:
        if not self._ready(ctx.viewport):
            return
        point = QVector3D(ctx.world)
        if self.points:
            first = self.points[0]
            snap_close = ctx.snap is not None and ctx.snap.kind == "close"
            if self._closes(first if snap_close else point):
                self._close(ctx.viewport)
                return
        self.hover_point = QVector3D(point)
        self.add_point(ctx.viewport, point)

    def on_double_click(self, ctx: ToolContext) -> None:
        # The first click of the pair already placed the point.
        self.finish(ctx.viewport)

    def on_hover(self, ctx: ToolContext) -> None:
        self.hover_point = QVector3D(ctx.world)
        self._cache = None
        ctx.viewport.update()

    def on_cancel(self, viewport) -> None:
        self._reset()
        viewport.update()

    def on_undo(self, viewport) -> bool:
        """Ctrl+Z while tracing takes back the last point only."""
        if not self.points:
            return False
        if self.through is not None:
            self.through = None
        elif self.spans:
            last = self.spans.pop()
            if last.kind == "arc" and self.draw_kind == "arc":
                self.through = QVector3D(last.through)   # only its end
        else:
            self.first_point = None
        self._sync()
        viewport.update()
        return True

    def claims_key(self, key: int, modifiers) -> bool:
        """L and A are the Line and Arc tools' shortcuts: while tracing they
        say what is drawn next."""
        return (key in (int(Qt.Key_L), int(Qt.Key_A))
                and not modifiers & (Qt.ControlModifier | Qt.AltModifier
                                     | Qt.MetaModifier))

    def on_key(self, viewport, key: int, modifiers) -> bool:
        if key in (int(Qt.Key_L), int(Qt.Key_A)):
            if not self.claims_key(key, modifiers):
                return False
            self.set_kind(viewport, "line" if key == int(Qt.Key_L) else "arc")
            return True
        if key in (int(Qt.Key_Return), int(Qt.Key_Enter)):
            if not self.points:
                return False
            self.finish(viewport)
            return True
        if key == int(Qt.Key_Backspace):
            return self.on_undo(viewport)
        return False

    def on_key_release(self, viewport, key: int) -> bool:
        if key == int(Qt.Key_Control) and self.ctrl_tapped(viewport):
            self.settings.cycle()
            self._cache = None
            self.refresh_hint(viewport)
            viewport.flash_status(self.settings.cycle_text(), 2500)
            viewport.update()
        return False

    def on_segments_value(self, viewport, count: int) -> None:
        """«12s»: how many segments the arcs are cut into (the one being
        drawn and the next ones)."""
        self.arc_segments = max(2, min(200, int(count)))
        self._cache = None
        viewport.flash_status(tr("Arc: {n} segments", n=self.arc_segments),
                              2500)
        viewport.update()

    def _typed_heading(self, start):
        """The way a typed length goes from ``start``: towards the cursor,
        or — with the cursor still on the point, as right after a click or a
        typed length — as the last segment went."""
        if self.hover_point is not None:
            delta = self.hover_point - start
            if delta.length() > 1e-6:
                return delta.normalized()
        return self._heading

    def on_value(self, viewport, value) -> bool:
        """Before the first point a number sets the measures; after it, it
        is how long the segment is from the last point, towards the cursor
        (negative: the other way), or ``x;y;z`` from that point. For an arc
        whose passing point is down, the length is its chord, start to end;
        the passing point stays where it was clicked."""
        if not self.points:
            ok = self.settings.typed(value)
            if ok:
                self._cache = None
                viewport.update()
            return ok
        start = self.points[-1]
        if isinstance(value, tuple):
            if len(value) != 3 or not all(isinstance(v, (int, float))
                                          for v in value):
                return False
            end = start + QVector3D(*value)
        else:
            if abs(value) < 1e-9:
                return False
            way = self._typed_heading(start)
            if way is None:
                viewport.flash_status(
                    tr("Move the cursor to say which way the segment goes."),
                    3500)
                return False
            end = start + way * value
        if (end - start).length() < 1e-9:
            return False
        if self._closes(end):
            self._close(viewport)
            return True
        self.hover_point = QVector3D(end)
        self.add_point(viewport, end)
        return True

    # ---- The result ------------------------------------------------------------
    def _ready(self, viewport) -> bool:
        problem = self.settings.problem()
        if problem:
            viewport.flash_status(problem, 5000)
            return False
        return True

    def result_group(self, spans, closed):
        """The group the path makes, or ``None``."""
        s = self.settings
        if s.mode == "wall":
            return motor.build_wall(s.loops(), motor.polyline(spans), closed,
                                    s.attrs(), name=tr("Wall"),
                                    smooth=motor.arc_joints(spans),
                                    section=s.section)
        spots = s.stations(spans, closed)
        poses = s.piece.poses(spots, s.upright, s.turn, s.anchor)
        info = {"spans": [span.to_json() for span in spans],
                "closed": closed, "spacing": s.spacing, "fit": s.fit,
                "upright": s.upright, "turn": s.turn, "anchor": s.anchor,
                "first": s.first, "last": s.last, "object": s.piece.name}
        return motor.build_repeat(
            s.piece, poses, name=tr("{name} (repeated)", name=s.piece.name),
            info=info)

    def finish(self, viewport, closed: bool = False) -> bool:
        """Make what the spans say; a passing point left without its end
        is not part of it."""
        if not self._ready(viewport):
            return False
        if not self.spans:
            self._reset()
            viewport.update()
            return False
        group = self.result_group(list(self.spans), closed)
        if group is None:
            # The trace stays, so the last point can be taken back.
            viewport.flash_status(self.settings.failure(self.spans, closed),
                                  6000)
            return False
        viewport.history.execute(InsertGroupCommand(group))
        self._reset()
        notify = getattr(viewport, "notify_scene_changed", None)
        if callable(notify):
            notify()
        viewport.update()
        return True

    # ---- The preview -------------------------------------------------------------
    def _preview(self) -> tuple:
        if self._cache is None:
            self._cache = self._make_preview()
        return self._cache

    def _pending(self) -> tuple:
        """``(spans, closed, loose lines)`` as they would be with the next
        point under the cursor."""
        spans = list(self.spans)
        hover = self.hover_point
        points = self.points
        if hover is None or not points:
            return spans, False, []
        if self.draw_kind == "arc" and self.through is None:
            # Only the passing point is being placed: a line to it.
            return spans, False, [(points[-1], hover)]
        closed = self._closes(hover)
        end = points[0] if closed else hover
        if (end - points[-1]).length() > 1e-5:
            spans.append(self._span_to(QVector3D(end)))
        return spans, closed, []

    def _make_preview(self) -> tuple:
        spans, closed, loose = self._pending()
        path = motor.polyline(spans)
        trace = list(zip(path, path[1:]))
        s = self.settings
        if s.problem():
            return [], trace + loose
        if not spans:
            if (s.mode == "repeat" and not self.points
                    and self.hover_point is not None):
                # Before the first click: the object itself on the cursor.
                pose = s.piece.pose(self.hover_point, QVector3D(1, 0, 0),
                                    s.upright, s.turn, s.anchor)
                return s.piece.preview([pose])
            return [], loose
        if s.mode == "wall":
            faces, lines = motor.wall_preview(s.loops(), path, closed,
                                              s.attrs(),
                                              motor.arc_joints(spans),
                                              s.section)
            return faces, (lines or trace) + loose
        spots = s.stations(spans, closed)[:motor.MAX_COPIES]
        poses = s.piece.poses(spots, s.upright, s.turn, s.anchor)
        faces, lines = s.piece.preview(poses)
        return faces, lines + trace + loose

    def preview_faces(self):
        return self._preview()[0]

    def rubber_band_lines(self):
        return self._preview()[1]

    def value_label(self):
        """The length of the segment being drawn, beside it and in the box
        (what typing sets); for an arc with its passing point down, its
        chord and radius. With the cursor on the last point, a zero where a
        typed length shows."""
        if not self.points or self.hover_point is None:
            return None
        from core.units import fmt_len
        a = self.points[-1]
        b = self.hover_point
        if (b - a).length() < 1e-5:
            return fmt_len(0.0), a
        text = fmt_len((b - a).length())
        if self.through is not None:
            span = self._span_to(b)
            if span.kind == "arc":
                text += " · R " + fmt_len(span.radius)
        return text, (a + b) * 0.5

    def status_clause(self) -> str:
        return tr("{kind} · L = line · A = arc · type a length + Enter · "
                  "Enter or double click = finish · Ctrl = {what}",
                  kind=tr("Line" if self.draw_kind == "line" else "Arc"),
                  what=self.settings.cycle_name())
