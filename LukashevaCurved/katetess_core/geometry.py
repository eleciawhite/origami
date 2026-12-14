"""Lines and cubic Beziers; all coordinates are Cartesian until SVG export."""
from dataclasses import dataclass, replace
import math

import numpy as np


@dataclass
class Segment:
    points: np.ndarray  # two points for a line, four for a cubic

    def __post_init__(self):
        self.points = np.asarray(self.points, dtype=float)
        if self.points.shape not in ((2, 2), (4, 2)) or not np.isfinite(self.points).all():
            raise ValueError("A segment needs two or four finite 2D points")

    @property
    def start(self):
        return self.points[0]

    @property
    def end(self):
        return self.points[-1]

    def at(self, t):
        p = self.points.copy()
        for n in range(len(p) - 1, 0, -1):
            p = (1 - t) * p[:n] + t * p[1:n + 1]
        return p[0]

    def split(self, t):
        p = self.points.copy()
        left, right = [p[0]], [p[-1]]
        for n in range(len(p) - 1, 0, -1):
            p = (1 - t) * p[:n] + t * p[1:n + 1]
            left.append(p[0])
            right.append(p[-1])
        return Segment(left), Segment(right[::-1])

    def portion(self, a, b):
        if a == 0 and b == 1:
            return self
        left = self.split(b)[0]
        return left if a == 0 else left.split(a / b)[1]

    def transformed(self, matrix=None, offset=(0, 0)):
        p = self.points if matrix is None else self.points @ np.asarray(matrix).T
        return Segment(p + offset)

    def coefficients(self, axis):
        p = self.points[:, axis]
        if len(p) == 2:
            return np.array([p[1] - p[0], p[0]])
        return np.array([-p[0] + 3*p[1] - 3*p[2] + p[3],
                         3*p[0] - 6*p[1] + 3*p[2], -3*p[0] + 3*p[1], p[0]])

    def bounds(self):
        ts = [0., 1.]
        for axis in (0, 1):
            ts.extend(real_roots(np.polyder(self.coefficients(axis))))
        p = np.array([self.at(t) for t in ts])
        return np.array([p.min(axis=0), p.max(axis=0)])


def real_roots(coefficients):
    coefficients = np.trim_zeros(np.asarray(coefficients, dtype=float), 'f')
    if len(coefficients) < 2:
        return []
    return [float(r.real) for r in np.roots(coefficients)
            if abs(r.imag) < 1e-8 and 0 < r.real < 1]


def clip_segment(segment, box):
    """Intersect with a rectangle by solving boundary crossings, without flattening."""
    ts = [0., 1.]
    for axis in (0, 1):
        for edge in (box[0][axis], box[1][axis]):
            if not math.isfinite(edge):
                continue
            c = segment.coefficients(axis).copy()
            c[-1] -= edge
            ts.extend(real_roots(c))
    ts = sorted(set(round(t, 13) for t in ts))
    result = []
    for a, b in zip(ts, ts[1:]):
        if b - a < 1e-12:
            continue
        mid = segment.at((a + b) / 2)
        if np.all(mid >= np.asarray(box[0]) - 1e-9) and np.all(mid <= np.asarray(box[1]) + 1e-9):
            result.append(segment.portion(a, b))
    return result


@dataclass
class Stroke:
    segments: list[Segment]
    color: str = 'red'
    opacity: float = 1.0
    label: str = ''

    def transformed(self, matrix=None, offset=(0, 0)):
        return replace(self, segments=[s.transformed(matrix, offset) for s in self.segments])


def rotation(degrees):
    a = math.radians(degrees)
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])


def bounds(strokes):
    boxes = [s.bounds() for stroke in strokes for s in stroke.segments]
    if not boxes:
        raise ValueError('The pattern contains no drawable geometry')
    return np.array([np.min([b[0] for b in boxes], axis=0),
                     np.max([b[1] for b in boxes], axis=0)])


def deduplicate(strokes):
    """Remove exact/reversed duplicate segments; report conflicting assignments."""
    seen, result, removed, conflicts = {}, [], 0, 0
    for stroke in strokes:
        kept = []
        for segment in stroke.segments:
            if np.max(np.linalg.norm(segment.points - segment.start, axis=1)) < 1e-9:
                removed += 1
                continue
            forward = tuple(np.round(segment.points, 8).flat)
            backward = tuple(np.round(segment.points[::-1], 8).flat)
            key = min(forward, backward)
            assignment = (stroke.color, stroke.opacity)
            if key in seen:
                if seen[key] == assignment:
                    removed += 1
                    continue
                conflicts += 1
            seen[key] = assignment
            kept.append(segment)
        if kept:
            result.append(replace(stroke, segments=kept))
    return result, removed, conflicts
