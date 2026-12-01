# SPDX-License-Identifier: GPL-3.0-or-later
"""The two things a traced path can make, with no interface.

**Wall**: a flat profile swept along the path (IngeTrazo's own Follow Me
engine), mitred at the corners. The profile is kept as 2D loops ``(u, v)``:
``u`` to the right of the way the path runs, ``v`` up.

**Repeat**: copies of one object at a spacing along the path. Every copy
shares the object's geometry, and its red axis follows the path.
"""
from __future__ import annotations

import math

from PySide6.QtGui import QMatrix4x4, QVector3D

KEY = "livepath"

#: More copies than this are not made: a spacing typed in millimetres by
#: mistake would freeze the program.
MAX_COPIES = 2000

#: The live preview draws the copies' own faces up to this many; past it,
#: each copy is drawn as its box.
MAX_PREVIEW_FACES = 4000

_EPS = 1e-6
_UP = QVector3D(0.0, 0.0, 1.0)


def clean_points(points, closed=False) -> list:
    """``points`` without the repeated ones."""
    out: list = []
    for p in points:
        if not out or (p - out[-1]).length() > 1e-5:
            out.append(QVector3D(p))
    if closed and len(out) > 1 and (out[0] - out[-1]).length() <= 1e-5:
        out.pop()
    return out


def _flat(d: QVector3D):
    """The unit heading of ``d`` in plan, or ``None`` when it is vertical."""
    h = QVector3D(d.x(), d.y(), 0.0)
    if h.length() <= 1e-5 * max(1.0, abs(d.z())):
        return None
    return h.normalized()


def _right_of(heading: QVector3D) -> QVector3D:
    return QVector3D.crossProduct(heading, _UP).normalized()


# ---- The path's spans ----------------------------------------------------------

#: How finely an arc is cut when nobody says: segments for a whole turn.
ARC_PER_TURN = 48


class Line:
    """A straight span."""

    kind = "line"

    def __init__(self, a, b) -> None:
        self.a, self.b = QVector3D(a), QVector3D(b)

    def point(self, t: float) -> QVector3D:
        return self.a + (self.b - self.a) * t

    def tangent(self, _t: float) -> QVector3D:
        return (self.b - self.a).normalized()

    def polyline(self) -> list:
        return [QVector3D(self.a), QVector3D(self.b)]

    def table(self, upright: bool) -> list:
        """``[(t, distance)]``: the distance run along the span at ``t``."""
        d = self.b - self.a
        length = d.length()
        if upright:
            plan = math.hypot(d.x(), d.y())
            if plan > 1e-5:                  # straight up: measure it as it is
                length = plan
        return [(0.0, 0.0), (1.0, length)]

    def to_json(self) -> list:
        return ["line", _xyz(self.a), _xyz(self.b)]


class Arc:
    """The arc from ``a`` to ``b`` passing through ``through``.
    ``segments`` is how many straight pieces a wall makes of it (``None``:
    as many as its angle asks for). Build it with :func:`arc_or_line`."""

    kind = "arc"

    def __init__(self, a, through, b, centre, u, v, radius, sweep,
                 segments=None) -> None:
        self.a, self.through, self.b = (QVector3D(a), QVector3D(through),
                                        QVector3D(b))
        self.centre, self.u, self.v = centre, u, v
        self.radius, self.sweep = radius, sweep
        self.segments = segments

    def point(self, t: float) -> QVector3D:
        if t <= 0.0:
            return QVector3D(self.a)
        if t >= 1.0:
            return QVector3D(self.b)
        g = self.sweep * t
        return (self.centre + self.u * (self.radius * math.cos(g))
                + self.v * (self.radius * math.sin(g)))

    def tangent(self, t: float) -> QVector3D:
        g = self.sweep * t
        return (self.v * math.cos(g) - self.u * math.sin(g)).normalized()

    def count(self) -> int:
        if self.segments:
            return max(2, int(self.segments))
        return max(4, int(math.ceil(ARC_PER_TURN * self.sweep / math.tau
                                    - 1e-3)))

    def polyline(self) -> list:
        n = self.count()
        return [self.point(i / n) for i in range(n + 1)]

    def table(self, upright: bool) -> list:
        if not upright:                      # along the true curve
            return [(0.0, 0.0), (1.0, self.radius * self.sweep)]
        n = 360
        out = [(0.0, 0.0)]
        before, run = self.a, 0.0
        for i in range(1, n + 1):
            p = self.point(i / n)
            d = p - before
            run += math.hypot(d.x(), d.y())
            before = p
            out.append((i / n, run))
        return out if run > 1e-5 else self.table(False)

    def to_json(self) -> list:
        return ["arc", _xyz(self.a), _xyz(self.through), _xyz(self.b),
                self.count()]


def arc_or_line(a, through, b, segments=None):
    """The :class:`Arc` through three points, or the straight :class:`Line`
    from ``a`` to ``b`` when they make no circle."""
    ab = through - a
    ac = b - a
    n = QVector3D.crossProduct(ab, ac)
    scale = ab.length() * ac.length()
    if scale <= 1e-12 or n.length() <= 1e-4 * scale:
        return Line(a, b)
    nn = QVector3D.dotProduct(n, n)
    centre = a + (QVector3D.crossProduct(n, ab) * QVector3D.dotProduct(ac, ac)
                  + QVector3D.crossProduct(ac, n)
                  * QVector3D.dotProduct(ab, ab)) / (2.0 * nn)
    radius = (a - centre).length()
    u = (a - centre).normalized()
    # a -> through -> b turns anticlockwise about n.
    v = QVector3D.crossProduct(n.normalized(), u).normalized()
    rb = b - centre
    sweep = math.atan2(QVector3D.dotProduct(rb, v),
                       QVector3D.dotProduct(rb, u)) % math.tau
    if sweep <= 1e-6:
        return Line(a, b)
    return Arc(a, through, b, centre, u, v, radius, sweep, segments)


def as_spans(path, closed=False) -> list:
    """``path`` as spans: it may be them already, or a list of points to
    join with straight ones (``closed``: and the last with the first)."""
    path = list(path)
    if not path or hasattr(path[0], "polyline"):
        return path
    pts = clean_points(path, closed)
    spans = [Line(a, b) for a, b in zip(pts, pts[1:])]
    if closed and len(pts) >= 3:
        spans.append(Line(pts[-1], pts[0]))
    return spans


def polyline(spans) -> list:
    """The spans as one string of points, the arcs cut into segments."""
    out: list = []
    for span in spans:
        pts = span.polyline()
        out += pts if not out else pts[1:]
    return out


def arc_joints(spans) -> list:
    """The points of :func:`polyline` inside an arc, where one of its
    segments meets the next: the seams a curved wall must not show."""
    return [p for span in spans if span.kind == "arc"
            for p in span.polyline()[1:-1]]


# ---- Wall --------------------------------------------------------------------

#: A seam bent more than this (cosine) is a real corner and stays drawn, as in
#: IngeTrazo's own sweep.
_SOFT_COS = 0.85


def _point_key(p) -> tuple:
    return (round(p.x(), 4), round(p.y(), 4), round(p.z(), 4))


def _edge_key(a, b) -> tuple:
    ka, kb = _point_key(a), _point_key(b)
    return (ka, kb) if ka <= kb else (kb, ka)


def _seams(rings, points, smooth) -> list:
    """The edges of the profile's rings that stand at the ``smooth`` points
    of the path."""
    if not smooth or not rings:
        return []
    wanted = {_point_key(p) for p in smooth}
    out = []
    for point, ring in zip(points, rings):
        if _point_key(point) in wanted:
            for lp in ring:
                out += [(a, lp[(i + 1) % len(lp)]) for i, a in enumerate(lp)]
    return out


def _soften(mesh, seams) -> None:
    for a, b in seams:
        va, vb = mesh.vertex_at(a), mesh.vertex_at(b)
        if va is None or vb is None or va is vb:
            continue
        edge = mesh.find_edge(va, vb)
        if edge is None or len(edge.faces) != 2:
            continue
        first, second = (f.normal().normalized() for f in edge.faces)
        if QVector3D.dotProduct(first, second) > _SOFT_COS:
            edge.soft = True


def rectangle_profile(width: float, height: float) -> list:
    return [[(0.0, 0.0), (width, 0.0), (width, height), (0.0, height)]]


def align_profile(loops, align: str = "center") -> list:
    """``loops`` placed against the traced line: its base on it, and the line
    along the profile's ``left`` side, its ``center`` or its ``right`` one."""
    us = [u for u, _v in loops[0]]
    vs = [v for _u, v in loops[0]]
    if align == "left":
        du = min(us)
    elif align == "right":
        du = max(us)
    else:
        du = (min(us) + max(us)) / 2.0
    dv = min(vs)
    return [[(u - du, v - dv) for u, v in lp] for lp in loops]


def profile_from_face(face, xform=None):
    """``(loops, attrs)`` of a face of the model, laid flat.

    A face lying on the ground reads as drawn: X across, Y up. A standing
    (or leaning) one keeps its own up. The paint comes along, without the
    texture's anchoring to the place it was."""
    def world(p):
        return xform.map(QVector3D(p)) if xform is not None else QVector3D(p)

    rings = [[world(v) for v in _positions(face.vertices)]]
    rings += [[world(v) for v in _positions(h)] for h in (face.holes or [])]
    n = QVector3D(face.normal())
    if xform is not None:
        n = xform.mapVector(n)
    n = n.normalized()
    if abs(n.z()) > 0.99:
        across, up = QVector3D(1, 0, 0), QVector3D(0, 1, 0)
    else:
        up = (_UP - n * QVector3D.dotProduct(_UP, n)).normalized()
        across = QVector3D.crossProduct(up, n).normalized()
    origin = rings[0][0]
    loops = [[(QVector3D.dotProduct(p - origin, across),
               QVector3D.dotProduct(p - origin, up)) for p in ring]
             for ring in rings]
    attrs = dict(getattr(face, "attrs", None) or {})
    tex = attrs.get("texture")
    if tex:
        attrs["texture"] = {k: v for k, v in tex.items() if k != "uvw"}
    return align_profile(loops, "left"), attrs


def _positions(seq):
    return [getattr(v, "position", v) for v in seq]


def _section(loops, points) -> tuple:
    """The profile stood at the first point, square to the first segment."""
    d = (points[1] - points[0]).normalized()
    heading = _flat(d)
    if heading is None:                      # a path that starts straight up
        for a, b in zip(points[1:], points[2:]):
            heading = _flat(b - a)
            if heading is not None:
                break
        right = _right_of(heading) if heading is not None else QVector3D(1, 0, 0)
        right = (right - d * QVector3D.dotProduct(right, d)).normalized()
    else:
        right = _right_of(heading)
    up = QVector3D.crossProduct(right, d).normalized()
    p0 = points[0]
    return [[p0 + right * u + up * v for u, v in lp] for lp in loops]


#: How the profile is held along the path: kept in vertical planes, or
#: square to the path (leaning with it on a slope).
SECTIONS = ("upright", "normal")


def _project(points, direction, anchor, normal):
    """``points`` slid along ``direction`` onto the plane through ``anchor``
    with ``normal`` (``None`` when they run parallel to it)."""
    k = QVector3D.dotProduct(direction, normal)
    if abs(k) < 1e-9:
        return None
    return [p + direction * (QVector3D.dotProduct(anchor - p, normal) / k)
            for p in points]


def upright_rings(loops, pts, closed):
    """The profile's rings at every point of the path, each in a VERTICAL
    plane: ``u`` stays level and ``v`` plumb however the path climbs, and
    the corners are mitred in plan. ``None`` if it cannot be done (the path
    turns straight back in plan), or when the path is straight up."""
    n = len(pts)
    spans = n if closed else n - 1
    dirs = [(pts[(i + 1) % n] - pts[i]).normalized() for i in range(spans)]
    heads, last = [], None
    for d in dirs:
        last = _flat(d) or last
        heads.append(last)
    first = next((h for h in heads if h is not None), None)
    if first is None:
        return None
    heads = [h or first for h in heads]

    def joint(i):
        if closed:
            a, b = heads[(i - 1) % spans], heads[i % spans]
        elif i == 0:
            return heads[0]
        elif i >= spans:
            return heads[-1]
        else:
            a, b = heads[i - 1], heads[i]
        total = a + b
        return None if total.length() < 1e-9 else total.normalized()

    right = _right_of(heads[0])
    ring = [[pts[0] + right * u + _UP * v for u, v in lp] for lp in loops]
    rings = []
    for i in range(n):
        plane = joint(i)
        if plane is None:
            return None
        direction = dirs[0] if i == 0 else dirs[i - 1]
        ring = [_project(lp, direction, pts[i], plane) for lp in ring]
        if any(lp is None for lp in ring):
            return None
        rings.append(ring)
    return rings


def _quad(corners):
    """``corners`` without repeated points, or ``None`` if fewer than three
    are left (a ring that does not move there adds nothing)."""
    out = []
    for p in corners:
        if not out or (p - out[-1]).length() >= 1e-9:
            out.append(p)
    if len(out) > 1 and (out[0] - out[-1]).length() < 1e-9:
        out.pop()
    return out if len(out) >= 3 else None


def _ring_faces(rings, closed, attrs=None, caps="both") -> list:
    """The wall as plain polygons: a quad per profile edge per span, and the
    end caps of an open path."""
    from core.geometry import Face
    out = []
    n = len(rings)
    for s in range(n if closed else n - 1):
        for lp0, lp1 in zip(rings[s], rings[(s + 1) % n]):
            m = len(lp0)
            for j in range(m):
                quad = _quad([lp0[j], lp0[(j + 1) % m],
                              lp1[(j + 1) % m], lp1[j]])
                if quad:
                    out.append(Face(quad, attrs=dict(attrs) if attrs else None))
    if not closed:
        near, far = rings[0], rings[-1]
        out.append(Face(list(reversed(near[0])),
                        [list(reversed(h)) for h in near[1:]],
                        attrs=dict(attrs) if attrs else None))
        if caps == "both":
            out.append(Face(list(far[0]), [list(h) for h in far[1:]],
                            attrs=dict(attrs) if attrs else None))
    return out


def _rings_and_faces(loops, pts, closed, attrs, section):
    """``(rings, faces)`` of the wall for ``section``, or ``(None, None)``;
    ``faces`` are the preview polygons, both end caps included."""
    from core.geometry import Face
    if section == "upright" and upright_rings(loops, pts, closed) is None \
            and _flat(pts[-1] - pts[0]) is None \
            and all(_flat(b - a) is None for a, b in zip(pts, pts[1:])):
        section = "normal"                   # straight up: no vertical plane
    if section == "upright":
        rings = upright_rings(loops, pts, closed)
        if rings is None:
            return None, None
        return rings, _ring_faces(rings, closed, attrs)
    from core.sweep import sweep_preview_faces, sweep_rings
    ring = _section(loops, pts)
    face = Face(ring[0], ring[1:] or [], attrs=dict(attrs) if attrs else None)
    got = sweep_rings(face, pts, closed)
    faces = sweep_preview_faces(face, pts, closed)
    if got is None or not faces:
        return None, None
    if not closed:                           # the preview has no near cap
        faces = faces + [Face(list(reversed(ring[0])),
                              [list(reversed(h)) for h in ring[1:]],
                              attrs=face.attrs)]
    return got[0], faces


def wall_preview(loops, points, closed=False, attrs=None, smooth=(),
                 section="upright") -> tuple:
    """``(faces, lines)`` of the wall as it would come out; empty when the
    path cannot be swept (it turns straight back, say)."""
    pts = clean_points(points, closed)
    if len(pts) < 2:
        return [], []
    closed = closed and len(pts) >= 3
    rings, faces = _rings_and_faces(loops, pts, closed, attrs, section)
    if not faces:
        return [], []
    # The seams of the arcs are left out, as the finished wall will not show
    # them (the ones along a real corner of a coarse arc stay).
    spans = len(pts) if closed else len(pts) - 1
    turns = [(pts[(i + 1) % len(pts)] - pts[i]).normalized()
             for i in range(spans)]
    bent = {_point_key(pts[i % len(pts)]) for i in range(len(turns))
            if (closed or i > 0)
            and QVector3D.dotProduct(turns[i - 1], turns[i]) <= _SOFT_COS}
    gentle = [p for p in smooth if _point_key(p) not in bent]
    hidden = {_edge_key(a, b) for a, b in _seams(rings, pts, gentle)}
    lines, seen = [], set()
    for f in faces:
        for lp in [f.vertices] + list(f.holes or []):
            for i, a in enumerate(lp):
                b = lp[(i + 1) % len(lp)]
                key = _edge_key(a, b)
                if key not in seen and key not in hidden:
                    seen.add(key)
                    lines.append((a, b))
    return faces, lines


def _mesh_from_rings(rings, closed):
    """The wall as a mesh, faces out, shallow bends between its facets
    softened as in IngeTrazo's own sweep."""
    from core.mesh import Mesh
    from core.orient import orient_outward
    mesh = Mesh()
    for face in _ring_faces(rings, closed):
        mesh.add_face(face.vertices, face.holes or None)
    if not mesh.faces:
        return None
    orient_outward(mesh)
    for e in mesh.edges:
        if len(e.faces) == 2 and not e.soft:
            a, b = (f.normal().normalized() for f in e.faces)
            if 0.85 < QVector3D.dotProduct(a, b) < 0.99995:
                e.soft = True
    return mesh


def build_wall(loops, points, closed=False, attrs=None, name="Wall",
               smooth=(), section="upright"):
    """The wall as one group, or ``None`` when the path cannot be swept.
    ``smooth``: the path points whose seams are softened (:func:`arc_joints`).
    ``section``: ``"upright"`` keeps the profile in vertical planes,
    ``"normal"`` square to the path."""
    from core.geometry import Face
    from core.group import Group
    from core.mesh import Mesh
    from core.sweep import sweep_profile
    pts = clean_points(points, closed)
    if len(pts) < 2:
        return None
    closed = closed and len(pts) >= 3
    rings, faces = _rings_and_faces(loops, pts, closed, None, section)
    if rings is None:
        return None
    flat = all(_flat(b - a) is None for a, b in zip(pts, pts[1:]))
    if section == "normal" or flat:
        ring = _section(loops, pts)
        mesh = Mesh()
        profile = mesh.add_face(ring[0], ring[1:] or None)
        if not sweep_profile(mesh, profile, pts, closed) or not mesh.faces:
            return None
    else:
        mesh = _mesh_from_rings(rings, closed)
        if mesh is None:
            return None
    _soften(mesh, _seams(rings, pts, smooth))
    if attrs:
        for f in mesh.faces:
            f.attrs.update(attrs)
    group = Group(mesh, name=name)
    group.ext = {KEY: {"mode": "wall", "closed": closed, "section": section,
                       "path": [_xyz(p) for p in pts],
                       "profile": [[[round(u, 6), round(v, 6)] for u, v in lp]
                                   for lp in loops]}}
    return group


def _xyz(p) -> list:
    return [round(p.x(), 6), round(p.y(), 6), round(p.z(), 6)]


# ---- Repeat: where the copies go -----------------------------------------------

def stations(path, closed=False, spacing=1.0, fit=True, upright=True,
             footprint=0.0, first=True, last=True) -> list:
    """``[(point, direction)]`` of every copy.

    ``path`` is a list of spans (or of points, see :func:`as_spans`). Each
    span — a straight stretch or a whole arc — is spread on its own, and
    every joint between two gets at most one copy. ``fit``: the copies reach
    both ends of the span, evenly, never further apart than ``spacing``.
    Otherwise they are exactly ``spacing`` apart from the start of the span;
    one that would run into the copy at the next joint (nearer than
    ``footprint``, the object's own length) is left out. ``upright``: the
    distance is measured in plan. ``first`` / ``last`` keep the copies at
    the two ends of an open path. No more than ``MAX_COPIES + 1`` are
    listed."""
    spans = as_spans(path, closed)
    if not spans or spacing <= _EPS:
        return []
    closed = closed and len(polyline(spans)) >= 4
    out: list = []
    for s, span in enumerate(spans):
        table = span.table(upright)
        length = table[-1][1]
        if length <= _EPS:
            continue
        # This span's start copy, its inner ones, and its far end only when
        # it is the very end of an open path.
        final = not closed and s == len(spans) - 1
        if fit:
            n = max(1, int(math.ceil(length / spacing - 1e-4)))
            runs = [length * i / n for i in range(n)]
            if final:
                runs.append(length)
        else:
            count = int(math.floor(length / spacing + 1e-4))
            runs = [0.0]
            for i in range(1, min(count, MAX_COPIES + 1) + 1):
                run = i * spacing
                left = length - run
                if left <= 1e-4:             # lands on the far joint
                    if final:
                        runs.append(length)
                    continue
                if not final and left < footprint - 1e-4:
                    continue
                runs.append(run)
        k = 1
        for run in runs:
            at_start = run <= 0.0
            at_end = run >= length - 1e-9
            if not closed and s == 0 and at_start and not first:
                continue
            if final and at_end and not last:
                continue
            while k < len(table) - 1 and table[k][1] < run:
                k += 1
            (t0, r0), (t1, r1) = table[k - 1], table[k]
            t = t0 + (t1 - t0) * ((run - r0) / (r1 - r0) if r1 > r0 else 0.0)
            t = min(1.0, max(0.0, t))
            out.append((span.point(t), span.tangent(t)))
            if len(out) > MAX_COPIES:
                return out
    return out


# ---- Repeat: the object ----------------------------------------------------------

class Piece:
    """The object being repeated: a copy of its own, so the one picked may
    be moved or deleted afterwards."""

    def __init__(self, group) -> None:
        from core.group import copy_group, group_frame, iter_painted_placements
        base = copy_group(group)
        if base.xform is None:               # a plain group: from here on its
            base.xform = QMatrix4x4()        # copies share its geometry
        base.component = True
        base.hidden = base.locked = False
        base.ext = None
        base.exploded = base.explode_offset = None
        self.group = base
        self.name = group.name
        # Which way its red axis points in plan: that is what follows the path.
        frame = group_frame(group)
        x = frame.mapVector(QVector3D(1, 0, 0)) if frame is not None \
            else QVector3D(1, 0, 0)
        heading = _flat(x) or QVector3D(1, 0, 0)
        self.yaw = math.degrees(math.atan2(heading.y(), heading.x()))
        origin = frame.map(QVector3D(0, 0, 0)) if frame is not None \
            else QVector3D(0, 0, 0)
        unturn = self._unturn()
        self.origin = unturn.map(origin)
        # Faces in the world, kept once for the preview.
        self.faces: list = []
        lo = [math.inf] * 3
        hi = [-math.inf] * 3
        for g, m, paint in iter_painted_placements(base):
            for f in g.mesh.faces:
                loops = [_positions(f.vertices)] + [_positions(h)
                                                    for h in (f.holes or [])]
                loops = [[m.map(QVector3D(p)) if m is not None else QVector3D(p)
                          for p in lp] for lp in loops]
                self.faces.append((loops, _preview_attrs(f.attrs, paint, m)))
        from core.group import placement_points
        for p in placement_points(base):
            q = unturn.map(QVector3D(float(p[0]), float(p[1]), float(p[2])))
            for k, c in enumerate((q.x(), q.y(), q.z())):
                lo[k] = min(lo[k], c)
                hi[k] = max(hi[k], c)
        if lo[0] > hi[0]:
            raise ValueError("empty object")
        self.lo, self.hi = tuple(lo), tuple(hi)
        if not _has_own_origin(group, frame, self.origin, self.lo, self.hi):
            self.origin = QVector3D(*self.lo)

    def _unturn(self) -> QMatrix4x4:
        m = QMatrix4x4()
        m.rotate(-self.yaw, 0.0, 0.0, 1.0)
        return m

    def anchor(self, mode: str = "base") -> QVector3D:
        """The object's point that sits on the path: the centre of its base,
        or its origin (its lowest corner, when it has none of its own)."""
        if mode == "origin":
            return QVector3D(self.origin)
        return QVector3D((self.lo[0] + self.hi[0]) / 2.0,
                         (self.lo[1] + self.hi[1]) / 2.0, self.lo[2])

    def footprint(self, turn: float = 0.0) -> float:
        """How much of the path one copy covers."""
        a = math.radians(turn)
        return (abs(math.cos(a)) * (self.hi[0] - self.lo[0])
                + abs(math.sin(a)) * (self.hi[1] - self.lo[1]))

    def pose(self, point, direction, upright=True, turn=0.0,
             anchor="base", fallback=None) -> QMatrix4x4:
        """The move that takes the object, as it was picked, to ``point``."""
        heading = _flat(direction) or fallback or QVector3D(1, 0, 0)
        if upright or _flat(direction) is None:
            x, z = heading, _UP
        else:
            x = direction.normalized()
            z = QVector3D.crossProduct(_right_of(heading), x).normalized()
        y = QVector3D.crossProduct(z, x).normalized()
        m = QMatrix4x4(x.x(), y.x(), z.x(), point.x(),
                       x.y(), y.y(), z.y(), point.y(),
                       x.z(), y.z(), z.z(), point.z(),
                       0.0, 0.0, 0.0, 1.0)
        m.rotate(turn, 0.0, 0.0, 1.0)
        m.translate(-self.anchor(anchor))
        return m * self._unturn()

    def poses(self, spots, upright=True, turn=0.0, anchor="base") -> list:
        out, last = [], None
        for point, direction in spots:
            out.append(self.pose(point, direction, upright, turn, anchor, last))
            last = _flat(direction) or last
        return out

    def box_lines(self, m) -> list:
        back = QMatrix4x4()
        back.rotate(self.yaw, 0.0, 0.0, 1.0)
        full = m * back
        (x0, y0, z0), (x1, y1, z1) = self.lo, self.hi
        c = [full.map(QVector3D(x, y, z))
             for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        idx = ((0, 1), (1, 3), (3, 2), (2, 0), (4, 5), (5, 7), (7, 6), (6, 4),
               (0, 4), (1, 5), (2, 6), (3, 7))
        return [(c[i], c[j]) for i, j in idx]

    def preview(self, poses) -> tuple:
        """``(faces, lines)``: the copies themselves while they are few
        enough to redraw on every mouse move, else their boxes."""
        from core.geometry import Face
        from core.group import transformed_attrs
        if not self.faces or len(self.faces) * len(poses) > MAX_PREVIEW_FACES:
            return [], [ln for m in poses for ln in self.box_lines(m)]
        faces, lines = [], []
        for m in poses:
            for loops, attrs in self.faces:
                moved = [[m.map(p) for p in lp] for lp in loops]
                faces.append(Face(moved[0], moved[1:],
                                  attrs=transformed_attrs(attrs, m) or None))
            lines += self.box_lines(m)
        return faces, lines


def _has_own_origin(group, frame, origin, lo, hi) -> bool:
    """Whether the group's origin is a point of its own.

    A component's is. A plain group made at the top level keeps none: its
    origin is the drawing's, carried along by every move since (IngeTrazo,
    MakeGroupCommand and carry_axes). One lying far from the object, further
    than the object's own size, is taken for that; one set on or by it (made
    inside a turned group, or with Change Axes) is kept."""
    if group.is_component():
        return True
    if frame is None:
        return False
    reach = max(h - low for low, h in zip(lo, hi)) + 1e-4
    return all(low - reach <= c <= h + reach
               for c, low, h in zip((origin.x(), origin.y(), origin.z()),
                                    lo, hi))


def _preview_attrs(attrs, paint, m) -> dict:
    from core.group import transformed_attrs
    out = dict(attrs or {})
    if not out.get("color") and not out.get("texture") and paint:
        out.update(paint)
    return transformed_attrs(out, m) if m is not None else out


def build_repeat(piece: Piece, poses, name="Repeat", info=None):
    """One group holding a placement per pose, all sharing the object's
    geometry."""
    from core.group import Group, copy_group
    from core.mesh import Mesh
    if not poses or len(poses) > MAX_COPIES:
        return None
    children = []
    for m in poses:
        child = copy_group(piece.group)
        child.xform = m * child.xform
        children.append(child)
    group = Group(Mesh(), name=name)
    group.adopt(children)
    group.component = False
    if info is not None:
        group.ext = {KEY: {"mode": "repeat", **info}}
    return group
