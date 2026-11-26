# SPDX-License-Identifier: GPL-3.0-or-later
"""Icons in the style of IngeTrazo's own, drawn by code (the base is the
style guide's)."""
from __future__ import annotations

import math

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import (
    QColor, QIcon, QIconEngine, QPainter, QPainterPath, QPen, QPixmap,
    QPolygonF)
from PySide6.QtWidgets import QApplication

_PX = 48
#: Line width as IngeTrazo draws it (3.0 at 65 %): about 1 px at 24 px.
_WIDTH = 3.0 * 0.65


def _ink() -> QColor:
    try:
        from views.theme import icon_ink
        return icon_ink()
    except Exception:  # noqa: BLE001 - outside the app
        app = QApplication.instance()
        if app is not None:
            c = app.palette().windowText().color()
            return QColor(c.red(), c.green(), c.blue())
        return QColor(40, 44, 52)


def _accent() -> QColor:
    try:
        from views.theme import accent_color
        return accent_color()
    except Exception:  # noqa: BLE001
        return QColor(232, 116, 42)


def _pen(color: QColor, width: float = _WIDTH, style=Qt.SolidLine) -> QPen:
    pen = QPen(color, width, style)
    pen.setJoinStyle(Qt.RoundJoin)
    pen.setCapStyle(Qt.RoundCap)
    return pen


def _fill(p: QPainter, shape, alpha: int) -> None:
    """``shape`` (a polygon or path) filled with the accent, no outline."""
    p.save()
    p.setPen(Qt.NoPen)
    c = _accent()
    c.setAlpha(alpha)
    p.setBrush(c)
    if isinstance(shape, QPainterPath):
        p.drawPath(shape)
    else:
        p.drawPolygon(shape)
    p.restore()


def _dot(p: QPainter, x: float, y: float, r: float = 3.0) -> None:
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(_accent())
    p.drawEllipse(QPointF(x, y), r, r)
    p.restore()


def _cube(p: QPainter, ink: QColor, cx: float, cy: float, r: float) -> None:
    """A cube seen corner-on, ``r`` from its centre to its top vertex,
    its faces tinted as IngeTrazo's boxes are."""
    k = 0.866 * r
    t, b = QPointF(cx, cy - r), QPointF(cx, cy + r)
    ul, ur = QPointF(cx - k, cy - r / 2), QPointF(cx + k, cy - r / 2)
    ll, lr = QPointF(cx - k, cy + r / 2), QPointF(cx + k, cy + r / 2)
    c = QPointF(cx, cy)
    left, right, lid = (QPolygonF([ul, c, b, ll]), QPolygonF([c, ur, lr, b]),
                        QPolygonF([t, ur, c, ul]))
    _fill(p, left, 150)
    _fill(p, right, 90)
    _fill(p, lid, 50)
    p.setBrush(Qt.NoBrush)
    for face in (left, right, lid):
        p.drawPolygon(face)


def _line(p, *pts):
    p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in pts]))


def _box(p, x, y, w, h, alpha=90):
    r = QRectF(x, y, w, h)
    _fill(p, QPolygonF([r.topLeft(), r.topRight(), r.bottomRight(), r.bottomLeft()]), alpha)
    p.drawRect(r)


def _liveline(p, ink):                       # a traced path and the pencil on it
    _line(p, (6, 40), (18, 28), (28, 34))
    _dot(p, 6, 40, 3.5)
    _dot(p, 18, 28, 3.5)
    _line(p, (28, 34), (26, 25), (38, 7), (44, 11), (32, 30), (28, 34))
    _fill(p, QPolygonF([QPointF(x, y) for x, y in ((26, 25), (38, 7), (44, 11), (32, 30))]), 140)


def _wall(p, ink):
    top = [(6, 16), (24, 8), (42, 18), (42, 24), (24, 14), (6, 22)]
    _fill(p, QPolygonF([QPointF(x, y) for x, y in top]), 90)
    _line(p, *top, top[0])
    _line(p, (6, 22), (6, 38))
    _line(p, (24, 14), (24, 30))
    _line(p, (42, 24), (42, 40))
    _line(p, (6, 38), (24, 30), (42, 40))


def _repeat(p, ink):
    for i, x in enumerate((6, 20, 34)):
        _box(p, x, 18 - 4 * i, 8, 20)
    _line(p, (4, 42), (44, 34))


def _rect(p, ink):
    _box(p, 14, 10, 20, 28)


def _face(p, ink):
    pts = [(8, 34), (14, 12), (30, 18), (40, 10), (40, 38)]
    _fill(p, QPolygonF([QPointF(x, y) for x, y in pts]), 90)
    _line(p, *pts, pts[0])


def _take(p, ink):                            # an arrow pointing at something
    pts = [(14, 8), (14, 36), (22, 29), (28, 41), (34, 38), (28, 27), (38, 26)]
    _fill(p, QPolygonF([QPointF(x, y) for x, y in pts]), 120)
    _line(p, *pts, pts[0])


def _side(p, x):                              # the traced line against the profile
    _box(p, 14, 14, 20, 22)
    p.save()
    p.setPen(_pen(_accent(), 4.0))
    _line(p, (x, 6), (x, 44))
    p.restore()


def _side_left(p, ink):
    _side(p, 14)


def _side_centre(p, ink):
    _side(p, 24)


def _side_right(p, ink):
    _side(p, 34)


def _anchor_base(p, ink):
    _box(p, 12, 10, 24, 28, 50)
    _dot(p, 24, 38, 5)


def _anchor_origin(p, ink):
    _line(p, (10, 8), (10, 38), (40, 38))
    _dot(p, 10, 38, 5)


def _fit(p, ink):
    _line(p, (4, 38), (44, 38))
    for x in (4, 22, 40):
        _box(p, x, 16, 4, 22, 140)


def _exact(p, ink):
    _line(p, (4, 38), (44, 38))
    for x in (4, 19, 34):
        _box(p, x, 16, 4, 22, 140)
    _line(p, (44, 30), (44, 44))


def _upright(p, ink):
    _line(p, (6, 42), (42, 24))
    for x in (10, 22, 34):
        _line(p, (x, 40 - (x - 6) / 2), (x, 22 - (x - 6) / 2))
        _dot(p, x, 40 - (x - 6) / 2, 3)


def _leaning(p, ink):
    _line(p, (6, 42), (42, 24))
    for x in (12, 24, 36):
        y = 42 - (x - 6) / 2
        _line(p, (x, y), (x - 8, y - 16))
        _dot(p, x, y, 3)


def _spacing(p, ink):
    _line(p, (10, 10), (10, 38))
    _line(p, (38, 10), (38, 38))
    _line(p, (12, 24), (36, 24))
    _line(p, (17, 19), (12, 24), (17, 29))
    _line(p, (31, 19), (36, 24), (31, 29))


def _object(p, ink):
    _cube(p, ink, 24, 24, 18)


_DRAW = {
    "liveline": _liveline, "wall": _wall, "repeat": _repeat, "rect": _rect,
    "face": _face, "take": _take, "side_left": _side_left,
    "side_centre": _side_centre, "side_right": _side_right,
    "anchor_base": _anchor_base, "anchor_origin": _anchor_origin,
    "fit": _fit, "exact": _exact, "upright": _upright, "leaning": _leaning,
    "spacing": _spacing, "object": _object,
}


class _Engine(QIconEngine):
    """Paints the drawing at whatever size is asked, with the ink and the
    accent of the moment (so a theme change needs no redrawing)."""

    def __init__(self, key: str) -> None:
        super().__init__()
        self._key = key

    def clone(self):
        return _Engine(self._key)

    def key(self):
        return "ingetrazo-ext-icon"

    def paint(self, painter, rect, mode, state):
        draw = _DRAW.get(self._key)
        if draw is None:
            return
        ink = _ink()
        painter.save()
        if mode == QIcon.Disabled:
            painter.setOpacity(painter.opacity() * 0.35)      # all of it, the accent too: half of it lit looked usable
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.translate(rect.x(), rect.y())
        painter.scale(rect.width() / _PX, rect.height() / _PX)
        painter.setPen(_pen(ink))
        painter.setBrush(Qt.NoBrush)
        draw(painter, ink)
        painter.restore()

    def pixmap(self, size, mode, state):
        pm = QPixmap(size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        self.paint(p, QRect(QPoint(0, 0), size), mode, state)
        p.end()
        return pm


def icon(key: str) -> QIcon:
    """The icon for ``key`` (a null icon for an unknown key)."""
    if key not in _DRAW:
        return QIcon()
    return QIcon(_Engine(key))


def panel_icon(app, key: str) -> dict:
    """``{"icon": icon(key)}`` to splat into ``app.add_panel(...)`` when
    this IngeTrazo takes one (older versions would refuse the argument
    and keep showing the title's initial)."""
    import inspect
    try:
        if "icon" in inspect.signature(app.add_panel).parameters:
            return {"icon": icon(key)}
    except (TypeError, ValueError):
        pass
    return {}
