"""Straight Fuse whirlpools and ammonites, including the spacing extension."""

import math
from typing import Any

import numpy as np
from numpy.typing import NDArray

from ..geometry import Segment, Stroke, rotation
from ..validation import color_name, count, number, only_keys

Points = NDArray[np.float64]
Result = tuple[list[Stroke], Points, list[str]]


def _sin(degrees: float) -> float:
    return math.sin(math.radians(degrees))


def _from(origin: Points, length: float, degrees: float) -> Points:
    """Angles are clockwise from positive y."""
    return origin + length * np.array([_sin(degrees), _sin(90 - degrees)])


def _triangle_angles(*angles: float) -> None:
    if any(not 1e-6 < angle < 180 - 1e-6 for angle in angles):
        raise ValueError("Angles must form nondegenerate triangles")


def _size(value: Any, context: str) -> float:
    length = number(value, context)
    if not 1e-9 <= length <= 1e9:
        raise ValueError(context + " must be between 1e-9 and 1e9")
    return float(length)


def _outline(vertices: list[Points]) -> Points:
    points = np.asarray(vertices, dtype=float)
    if not np.isfinite(points).all() or np.max(np.abs(points)) > 1e12:
        raise ValueError("Pattern too large; reduce layers or growth angles")
    if np.linalg.norm(points[0] - points[-1]) > 1e-12:
        points = np.vstack([points, points[0]])
    return points


def _line(a: Points, b: Points, color: str, label: str) -> Stroke:
    return Stroke([Segment(np.array([a, b]))], color, label=label)


def ammonite(settings: dict[str, Any]) -> Result:
    """Build mirrored triangles with an optional center crease."""
    ctx = "pattern.ammonite"
    only_keys(
        settings,
        {
            "central_angle_degrees",
            "spirality_degrees",
            "initial_length",
            "layers",
            "spacing_multiplier",
            "centerline",
            "cross_color",
            "diagonal_color",
        },
        ctx,
    )
    central = number(settings.get("central_angle_degrees", 30), ctx)
    spiral = number(settings.get("spirality_degrees", 15), ctx)
    third = 90 - central / 2 - spiral
    _triangle_angles(central, spiral, third, 180 - spiral - third)
    layers = count(settings.get("layers", 20), ctx + ".layers")
    length = _size(settings.get("initial_length", 1), ctx + ".initial_length")
    spacing = _size(
        settings.get("spacing_multiplier", 1),
        ctx + ".spacing_multiplier",
    )
    cross = color_name(settings.get("cross_color", "blue"))
    diagonal = color_name(settings.get("diagonal_color", "red"))
    centerline = settings.get("centerline", False)
    if not isinstance(centerline, bool):
        raise ValueError(ctx + ".centerline must be true or false")
    ratio = _sin(180 - spiral - third) / _sin(third)
    a = np.zeros(2)
    b = _from(a, length, 0)
    c = _from(a, length * ratio, spiral)
    mirror = np.array([1, -1])
    outline = [c.copy(), a.copy(), c * mirror]
    strokes = []
    descriptions = []

    def advance(a: Points, c: Points) -> tuple[Points, Points]:
        step = float(np.linalg.norm(c - a)) * _sin(spiral)
        return _from(a, step * spacing, 90), _from(c, step * (spacing - 1), 90)

    a, b = advance(a, c)
    for layer in range(layers + 1):
        length = float(np.linalg.norm(b - a))
        if not 1e-9 <= length <= 1e9:
            raise ValueError("Ammonite layers exceed the usable size range")
        c = _from(a, length * ratio, spiral)
        if layer == layers:
            outline.extend([c * mirror, c])
            break
        for end, color in (
            (b, cross),
            (b * mirror, cross),
            (c, diagonal),
            (c * mirror, diagonal),
        ):
            label = f"ammonite layer {layer + 1}"
            strokes.append(_line(a, end, color, label))
        descriptions.append(
            f"# ammonite layer {layer + 1}: width {2*length:g}",
        )
        a, b = advance(a, c)
    if centerline:
        # All A vertices lie on y=0, from the tip to the final cut edge.
        # The center crease shares the transverse crease assignment.
        end = (c + c * mirror) / 2
        strokes.append(_line(outline[1], end, cross, "ammonite centerline"))
    return strokes, _outline(outline), descriptions


def whirlpool(settings: dict[str, Any]) -> Result:
    """Build rotated triangle rows and a truncated-tip outline."""
    ctx = "pattern.whirlpool"
    only_keys(
        settings,
        {
            "polygon_sides",
            "rotation_degrees",
            "spirality_degrees",
            "layers",
            "initial_length",
            "angle_offsets_degrees",
            "cross_color",
            "diagonal_color",
        },
        ctx,
    )
    sides = count(settings.get("polygon_sides", 4), ctx + ".polygon_sides")
    layers = count(settings.get("layers", 8), ctx + ".layers")
    if not 2 <= sides <= 64 or sides * layers > 20000:
        raise ValueError(
            "Use 2 to 64 polygon sides and at most 20000 triangles",
        )
    rho = number(settings.get("rotation_degrees", 20), ctx)
    sigma = number(settings.get("spirality_degrees", 40), ctx)
    beta = 180 / sides + rho / 2
    gamma = 180 - sigma - beta
    _triangle_angles(sigma, beta, gamma)
    length = _size(settings.get("initial_length", 10), ctx + ".initial_length")
    cross = color_name(settings.get("cross_color", "red"))
    diagonal = color_name(settings.get("diagonal_color", "blue"))
    original = settings.get("angle_offsets_degrees")
    if original is None:
        offsets = np.arange(sides, dtype=float) * rho
    else:
        if not isinstance(original, list) or len(original) != sides:
            raise ValueError("angle_offsets_degrees needs one angle per side")
        offsets = np.array([number(v, ctx) for v in original])
    original_offsets = offsets.copy()
    origin = np.zeros(2)
    rows = []
    descriptions = []
    for layer in range(layers):
        if not 1e-9 <= length <= 1e9:
            raise ValueError("Whirlpool layers exceed the usable size range")
        row = []
        for offset in offsets:
            a = origin.copy()
            b = _from(a, length * _sin(gamma) / _sin(beta), sigma)
            c = _from(a, length, 0)
            triangle = (np.array([a, b, c]) - a) @ rotation(-offset).T + a
            row.append(triangle)
            origin = triangle[2]
        rows.append(row)
        descriptions.append(f"# whirlpool layer {layer + 1}: side {length:g}")
        delta = row[1][1] - row[0][1]
        length = float(np.linalg.norm(delta))
        angle = math.degrees(math.atan2(delta[0], delta[1]))
        angle -= original_offsets[1]
        offsets = original_offsets + angle
        origin = _from(row[0][1], -length, angle)

    # Fold assignments are configurable starting values; verify intended folds.
    strokes = []
    for layer, row in enumerate(rows):
        for a, b, c in row:
            for start, end, color in (
                (a, b, diagonal),
                (b, c, cross),
                (c, a, cross),
            ):
                label = f"whirlpool layer {layer + 1}"
                strokes.append(_line(start, end, color, label))
    vertices = [row[0][0] for row in rows]
    a, b, c = rows[-1][0]
    vertices.append(a + b - c)  # 180-degree reflection about midpoint of AB.
    vertices.extend(triangle[1] for triangle in rows[-1])
    vertices.extend(row[-1][2] for row in reversed(rows))
    vertices.extend(triangle[0] for triangle in reversed(rows[0]))
    return strokes, _outline(vertices), descriptions
