"""Exact quadratic conversion and validation for Elecia's shell generators."""

import math
from typing import Any

import numpy as np
from numpy.typing import NDArray

from ...geometry import Segment, Stroke
from ...validation import color_name, count, number

Points = NDArray[np.float64]
Result = tuple[list[Stroke], Points | Stroke, list[str]]


def sin(angle: float) -> float:
    return math.sin(math.radians(angle))


def step(origin: Points, length: float, angle: float) -> Points:
    return origin + length * np.array([sin(angle), sin(90 - angle)])


def positive(value: Any, name: str) -> float:
    result = float(number(value, name))
    if not 1e-9 <= result <= 1e9:
        raise ValueError(name + " must be between 1e-9 and 1e9")
    return result


def boolean(value: Any, name: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(name + " must be true or false")
    return value


def layers(settings: dict[str, Any], default: int) -> int:
    result = int(count(settings.get("layers", default), "layers"))
    if result > 1000:
        raise ValueError("Shells support at most 1000 layers")
    return result


def color(settings: dict[str, Any], key: str, default: str) -> str:
    return str(color_name(settings.get(key, default)))


def quadratic(a: Points, control: Points, b: Points) -> Segment:
    """Degree elevation preserves the quadratic exactly, without fitting."""
    first = a + (control - a) * 2 / 3
    second = b + (control - b) * 2 / 3
    controls = np.array([a, first, second, b])
    return Segment(controls)


def line(a: Points, b: Points) -> Segment:
    return Segment(np.array([a, b]))


def curved(a: Points, b: Points, scale: float) -> Segment:
    if scale == 1:
        return line(a, b)
    return quadratic(a, (a + b) / (2 * scale), b)


def outline(vertices: list[Points]) -> Points:
    points = np.asarray(vertices, dtype=float)
    if not np.isfinite(points).all() or np.max(np.abs(points)) > 1e12:
        raise ValueError("Shell too large; reduce growth or layers")
    if not np.array_equal(points[0], points[-1]):
        points = np.vstack([points, points[0]])
    return points
