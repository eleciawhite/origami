"""Clip lines and cubic Beziers to a simple polygon without flattening."""

import numpy as np
from numpy.typing import NDArray

from .geometry import Segment, real_roots

Points = NDArray[np.float64]


def contains(
    point: Points,
    polygon: Points,
    include_boundary: bool = True,
) -> bool:
    """Even/odd membership, including concave outlines."""
    inside = False
    for a, b in zip(polygon, polygon[1:]):
        delta = b - a
        length = float(np.linalg.norm(delta))
        if length < 1e-12:
            continue
        offset = point - a
        cross = delta[0] * offset[1] - delta[1] * offset[0]
        along = float(offset @ delta)
        if abs(cross) <= 1e-9 * length:
            if -1e-9 * length <= along <= length * length + 1e-9 * length:
                return include_boundary
        if (a[1] > point[1]) != (b[1] > point[1]):
            x = a[0] + (point[1] - a[1]) * delta[0] / delta[1]
            if point[0] < x:
                inside = not inside
    return inside


def clip_polygon(
    segment: Segment, polygon: Points, include_boundary: bool = True
) -> list[Segment]:
    """Split at finite edge intersections, then retain interior pieces."""
    ts = [0.0, 1.0]
    for a, b in zip(polygon, polygon[1:]):
        delta = b - a
        length = float(np.linalg.norm(delta))
        if length < 1e-12:
            continue
        # Signed distance polynomial from the edge's supporting line.
        normal = np.array([-delta[1], delta[0]]) / length
        c = normal[0] * segment.coefficients(0)
        c = c + normal[1] * segment.coefficients(1)
        c[-1] -= normal @ a
        if np.max(np.abs(c)) < 1e-10:
            # Coincident curves still split at the finite edge's endpoints.
            axis = int(np.argmax(np.abs(delta)))
            for endpoint in (a, b):
                coeff = segment.coefficients(axis).copy()
                coeff[-1] -= endpoint[axis]
                ts.extend(real_roots(coeff))
        else:
            for t in real_roots(c):
                along = float((segment.at(t) - a) @ delta) / length**2
                if -1e-9 <= along <= 1 + 1e-9:
                    ts.append(t)
    ts = sorted(set(round(t, 13) for t in ts))
    result = []
    for start, end in zip(ts, ts[1:]):
        if end - start > 1e-12:
            midpoint = segment.at((start + end) / 2)
            if contains(midpoint, polygon, include_boundary):
                result.append(segment.portion(start, end))
    return result
