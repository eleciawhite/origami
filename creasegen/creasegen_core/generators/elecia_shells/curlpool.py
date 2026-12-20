"""Curlpool triangles and Alicorn cubics, with optional tips and extensions."""

import math
from typing import Any

import numpy as np

from ...geometry import Segment, Stroke
from ...validation import number, only_keys
from ..fuse import whirlpool
from .common import (
    Result,
    boolean,
    color,
    layers,
    line,
    outline,
    quadratic,
    sin,
    step,
)


def generate(settings: dict[str, Any], alicorn: bool = False) -> Result:
    allowed = {
        "model",
        "polygon_sides",
        "rotation_degrees",
        "spirality_degrees",
        "layers",
        "initial_length",
        "cut_tip",
        "bottom_extension",
    }
    allowed |= (
        {"closed_rows", "row_color"}
        if alicorn
        else {"curve_bulge", "cross_color", "diagonal_color"}
    )
    only_keys(settings, allowed, "pattern.elecia_shells")
    n = layers(settings, 6)
    sides = settings.get("polygon_sides", 3)
    rho = number(settings.get("rotation_degrees", 10), "rotation_degrees")
    sigma = number(settings.get("spirality_degrees", 20), "spirality_degrees")
    if not isinstance(sides, int) or isinstance(sides, bool) or sides < 3:
        raise ValueError("polygon_sides must be an integer of at least 3")
    if alicorn and sides != 3:
        raise ValueError("Alicorn requires polygon_sides=3")
    if not 0 <= rho <= 180 / sides or not 0 < sigma <= 90 - 180 / sides:
        raise ValueError(
            "Curlpool needs 0<=rho<=180/sides, 0<sigma<=90-180/sides",
        )
    cut_tip = boolean(settings.get("cut_tip", False), "cut_tip")
    if not cut_tip and rho <= 1e-6:
        raise ValueError("An uncut Curlpool tip requires positive rotation")
    bulge = number(settings.get("curve_bulge", 0.2), "curve_bulge")
    if not 0 <= bulge <= 1:
        raise ValueError("curve_bulge must be between 0 and 1")
    extension = number(settings.get("bottom_extension", 0), "bottom_extension")
    if extension < 0 or (extension and n < 2):
        raise ValueError("Extension must be nonnegative and needs 2+ layers")
    if alicorn and extension:
        raise ValueError("Alicorn does not support a bottom extension")
    closed = boolean(settings.get("closed_rows", False), "closed_rows")
    cross = color(settings, "cross_color", "red")
    diagonal = color(settings, "diagonal_color", "blue")
    row_color = color(settings, "row_color", "red")

    # The straight Fuse construction supplies the same A/B/C triangles.
    raw, _, notes = whirlpool(
        {
            "polygon_sides": sides,
            "rotation_degrees": rho,
            "spirality_degrees": sigma,
            "layers": n,
            "initial_length": settings.get("initial_length", 10),
        }
    )
    triangles = np.array(
        [
            [
                raw[i].segments[0].start,
                raw[i].segments[0].end,
                raw[i + 1].segments[0].end,
            ]
            for i in range(0, len(raw), 3)
        ]
    ).reshape(n, sides, 3, 2)
    strokes = []
    for i, row in enumerate(triangles):
        label = f"{'alicorn' if alicorn else 'curlpool'} row {i+1}"
        if alicorn:
            points = np.array([row[0][0], row[0][2], row[1][2], row[2][2]])
            segments = [Segment(points)]
            if closed:
                segments.append(line(points[-1], points[0]))
            strokes.append(Stroke(segments, row_color, label=label))
        else:
            for a, b, c in row:
                midpoint = (a + b) / 2
                ab = (
                    quadratic(a, midpoint * (1 - bulge) + c * bulge, b)
                    if bulge
                    else line(a, b)
                )
                strokes.extend(
                    [
                        Stroke([ab], diagonal, label=label),
                        Stroke([line(b, c)], diagonal, label=label),
                        Stroke([line(c, a)], cross, label=label),
                    ]
                )
    delta = triangles[-1][1][1] - triangles[-1][0][1]
    length = float(np.linalg.norm(delta))
    angle = math.degrees(math.atan2(delta[0], delta[1]))
    c0 = step(triangles[-1][0][1], -length, angle - rho)
    vertices = [row[0][0] for row in triangles] + [c0]
    if cut_tip:
        vertices.extend(t[1] for t in triangles[-1])
    else:
        tip_angle = (180 - rho) / 2
        tip = step(
            triangles[-1][0][1],
            length * sin(tip_angle) / sin(rho),
            tip_angle + angle,
        )
        vertices.extend([tip, triangles[-1][-1][1]])
        if not alicorn:
            previous = c0
            for triangle in triangles[-1]:
                b = triangle[1]
                strokes.append(Stroke([line(previous, b)], cross, label="tip"))
                strokes.append(Stroke([line(tip, b)], diagonal, label="tip"))
                previous = b
    vertices.extend(row[-1][2] for row in reversed(triangles))
    if extension:
        length = extension * float(
            np.linalg.norm(triangles[0][0][0] - triangles[-1][0][0])
        )
        cuts = []
        previous = np.zeros(2)
        midpoint = np.zeros(2)
        for i, (a, b, c) in enumerate(triangles[0]):
            delta = a - triangles[1][i][0]
            angle = math.degrees(math.atan2(delta[0], delta[1]))
            extended = step(a, length, angle)
            if i > 0:
                strokes.append(
                    Stroke(
                        [line(a, extended)],
                        cross,
                        label="bottom extension",
                    )
                )
                strokes.append(
                    Stroke(
                        [line(midpoint, (extended + previous) / 2)],
                        diagonal,
                        label="bottom extension",
                    )
                )
            cuts.append(extended)
            previous = extended
            midpoint = (a + c) / 2
        delta = c - b
        angle = math.degrees(math.atan2(delta[0], delta[1]))
        extended = step(c, length, angle)
        cuts.append(extended)
        strokes.append(
            Stroke(
                [line(midpoint, (extended + previous) / 2)],
                diagonal,
                label="bottom extension",
            )
        )
        vertices.extend(reversed(cuts))
    else:
        vertices.extend(t[0] for t in reversed(triangles[0]))
    return (
        strokes,
        outline(vertices),
        [s.replace("whirlpool", "curlpool") for s in notes],
    )
