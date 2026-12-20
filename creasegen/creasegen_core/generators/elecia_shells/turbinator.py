"""Turbinator's asymmetric triangles and the Turbinator2 conch extension."""

from typing import Any

import numpy as np

from ...geometry import Stroke
from ...validation import count, number, only_keys
from .common import (
    Result,
    boolean,
    color,
    curved,
    layers,
    line,
    outline,
    positive,
    sin,
    step,
)


def generate(settings: dict[str, Any], conch: bool = False) -> Result:
    allowed = {
        "model",
        "central_left_degrees",
        "central_right_degrees",
        "spirality_left_degrees",
        "spirality_right_degrees",
        "layers",
        "initial_width",
        "curve_scale",
        "cut_tip",
        "cross_color",
        "diagonal_color",
        "tip_color",
    }
    allowed |= (
        {"bottom_extension", "bottom_pleats", "bottom_color"}
        if conch
        else {"kite_layers", "angle_growth"}
    )
    only_keys(settings, allowed, "pattern.elecia_shells")
    left = number(settings.get("central_left_degrees", 15), "central_left")
    right = number(settings.get("central_right_degrees", 15), "central_right")
    if not 0 <= left < 90 or not 0 <= right < 90 or left + right < 1e-6:
        raise ValueError("Central angles must be in [0,90) with positive sum")
    sal = number(settings.get("spirality_left_degrees", 12), "spirality_left")
    sar = number(
        settings.get("spirality_right_degrees", 15),
        "spirality_right",
    )
    n = layers(settings, 15)
    width = positive(settings.get("initial_width", 1), "initial_width")
    scale = positive(settings.get("curve_scale", 0.95), "curve_scale")
    cut_tip = boolean(settings.get("cut_tip", True), "cut_tip")
    growth = number(settings.get("angle_growth", 0), "angle_growth")
    if growth <= -1:
        raise ValueError("angle_growth must be greater than -1")
    kite = number(settings.get("kite_layers", 0), "kite_layers")
    if not kite.is_integer() or not 0 <= kite <= n:
        raise ValueError("kite_layers must be an integer from 0 to layers")
    extension = number(
        settings.get("bottom_extension", 0.3 if conch else 0),
        "bottom_extension",
    )
    if extension < 0:
        raise ValueError("bottom_extension must be nonnegative")
    pleats = count(settings.get("bottom_pleats", 7), "bottom_pleats")
    cross = color(settings, "cross_color", "red")
    diagonal = color(settings, "diagonal_color", "blue")
    tip_color = color(settings, "tip_color", "green")
    bottom_color = color(settings, "bottom_color", "magenta")
    a = np.zeros(2)
    br = step(a, width * sin(90 - left) / sin(left + right), right)
    bl = step(a, width * sin(90 - right) / sin(left + right), -left)
    vertices = [br.copy(), bl.copy()] if cut_tip else [br.copy(), a, bl.copy()]
    previous = a
    kite_left, kite_right = bl, br
    strokes = []
    notes = []
    for i in range(n + 1):
        if not 1e-6 < sal < 90 - left - 1e-6:
            raise ValueError("Left spirality must stay between 0 and 90-caL")
        if not 1e-6 < sar < 90 - right - 1e-6:
            raise ValueError("Right spirality must stay between 0 and 90-caR")
        positive(width, "layer width")
        cl_angle, cr_angle = 90 - left - sal, 90 - right - sar
        numerator = width * sin(90 + left) * sin(90 + right)
        denom_left = sin(sar) / sin(sal) * sin(cl_angle) * sin(90 + right)
        denominator = denom_left + sin(cr_angle) * sin(90 + left)
        acr = numerator / denominator
        acl = acr * sin(sar) / sin(sal)
        abl = acl * sin(cl_angle) / sin(90 + left)
        abr = acr * sin(cr_angle) / sin(90 + right)
        a = step(bl, abl, 90)
        br = step(a, abr, 90)
        cr = step(a, acr, 90 - sar)
        cl = step(a, acl, -(90 - sal))
        if i == n:
            break
        label = f"shell layer {i + 1}"
        if conch:
            # Reverse diagonal direction matches the original Path patches.
            edges = [
                (a, br, cross),
                (cr, a, diagonal),
                (a, bl, cross),
                (cl, a, diagonal),
            ]
        elif scale == 1:
            edges = [(bl, br, cross), (a, cl, diagonal), (a, cr, diagonal)]
        else:
            edges = [
                (a, br, cross),
                (a, bl, cross),
                (a, cl, diagonal),
                (a, cr, diagonal),
            ]
        for start, end, assignment in edges:
            segment = curved(start, end, scale)
            strokes.append(Stroke([segment], assignment, label=label))
        if i == n - kite:
            kite_left, kite_right = bl.copy(), br.copy()
        if not cut_tip and i == 0:
            strokes.append(Stroke([line(previous, a)], tip_color, label="tip"))
        bl, br = cl, cr
        width = float(np.linalg.norm(cr - cl))
        previous = a
        notes.append(f"# shell layer {i+1}: saL={sal:g}, saR={sar:g}")
        sal *= 1 + growth
        sar *= 1 + growth

    if conch and extension:
        height = extension * float(np.linalg.norm(vertices[0] - cl))
        extend_left, extend_right = step(cl, height, 0), step(cr, height, 0)
        vertices.extend([cl, extend_left, extend_right, cr])
        spacing = float(np.linalg.norm(cr - cl)) / (pleats + 1)
        last = extend_left
        for i in range(pleats):
            top = step(cl, (i + 1) * spacing, 90)
            bottom = step(top, height, 0)
            points = [last, top, bottom] if i % 2 == 0 else [last, bottom]
            strokes.append(
                Stroke(
                    [line(p, q) for p, q in zip(points, points[1:])],
                    bottom_color,
                    label="conch bottom",
                )
            )
            last = top if i % 2 == 0 else bottom
        strokes.append(
            Stroke(
                [line(last, extend_right)],
                bottom_color,
                label="conch bottom",
            )
        )
    elif kite:
        middle = step(cl, float(np.linalg.norm(cr - cl)) / 2, 90)
        vertices.extend([kite_left, middle, kite_right])
    else:
        vertices.extend([cl, cr])
    return strokes, outline(vertices), notes
