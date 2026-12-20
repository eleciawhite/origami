"""Lommel half-shell and mirrored constructions with exact curves."""

from typing import Any

import numpy as np

from ...geometry import Segment, Stroke
from ...validation import number, only_keys
from .common import Result, boolean, color, layers, line, outline, positive
from .common import quadratic


def generate(settings: dict[str, Any]) -> Result:
    only_keys(
        settings,
        {
            "model",
            "growth_ratio",
            "layers",
            "doubled",
            "offset_step",
            "initial_width",
            "initial_height",
            "cross_curve",
            "diagonal_curve",
            "curve_divisor",
            "start_x_multiplier",
            "cross_color",
            "diagonal_color",
        },
        "pattern.elecia_shells",
    )
    ratio = positive(settings.get("growth_ratio", 1.08), "growth_ratio")
    n = layers(settings, 16)
    double = boolean(settings.get("doubled", False), "doubled")
    offset = number(settings.get("offset_step", 0.02), "offset_step")
    if offset < 0:
        raise ValueError("offset_step must be nonnegative")
    gamma = positive(settings.get("initial_width", 1), "initial_width")
    beta = positive(settings.get("initial_height", 1), "initial_height")
    divisor = positive(settings.get("curve_divisor", 2.1), "curve_divisor")
    multiplier = positive(
        settings.get("start_x_multiplier", 1.05), "start_x_multiplier"
    )
    cf = settings.get("cross_curve", "mean")
    cd = settings.get("diagonal_curve", "mean")
    modes = ("straight", "vertical", "offset_x", "mean", "axis")
    if cf not in modes or cd not in modes:
        raise ValueError(
            "Curve must be straight, vertical, offset_x, mean or axis",
        )
    cross = color(settings, "cross_color", "red")
    diagonal = color(settings, "diagonal_color", "blue")

    def curve(a, b, mode) -> Segment:
        if mode == "straight":
            return line(a, b)
        x = (a[0] + b[0]) / divisor
        y = (a[1] + b[1]) / 2
        if mode == "vertical":
            x = a[0]
        elif mode == "offset_x":
            x = a[0] * multiplier
        elif mode == "axis":
            y = 0.0
        return quadratic(a, np.array([x, y]), b)

    a, b, c = np.array([[gamma, 0], [gamma, beta], [2 * gamma, 0]])
    mirror = np.array([1, -1])
    origin = np.array([0, beta / ratio])
    vertices = [origin * mirror, origin] if double else [a.copy(), b.copy()]
    strokes = []
    notes = []
    for i in range(n):
        if double:
            shift = np.array([0, offset * i])
            a, b, c = a + shift, b + shift, c + shift
        ba = positive(np.linalg.norm(b - a), "layer height")
        d = c + (0, ratio * ba)
        f = np.array([(b[0] + c[0]) / 2, b[1] + (ratio - 1) * ba / 2])
        if double:
            for end, mode, assignment in ((f, cf, cross), (d, cd, diagonal)):
                strokes.append(
                    Stroke(
                        [curve(c * mirror, end * mirror, mode)],
                        assignment,
                        label=f"lower layer {i+1}",
                    )
                )
        for end, mode, assignment in ((f, cf, cross), (d, cd, diagonal)):
            strokes.append(
                Stroke(
                    [curve(c, end, mode)],
                    assignment,
                    label=f"upper layer {i+1}",
                )
            )
        a, b, c = c, d, c + ((gamma / beta) * ratio * ba, 0)
        notes.append(f"# lommel layer {i+1}: height={ba:g}")
    if double:
        outer = d + (gamma, offset * n)
        vertices.extend([outer, outer * mirror])
    else:
        vertices.extend([d, c])
    return strokes, outline(vertices), notes
