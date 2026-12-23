r"""Construct asymmetric shell crease patterns from paired triangles.

The aim is a folded shell with a three-dimensional coil, including conical
(turbinate) and separated-whorl (scalariform) forms. Independent left/right
angles let the two sides develop differently; curved creases give the paper
additional shape. This module constructs the flat pattern, not a prediction
of its folded surface. Handedness and final shape also depend on how it folds.

Coordinates and points
----------------------
Lengths here are pattern units. The project pipeline later sizes the pattern
to the requested physical dimensions, clips creases, and adds the black cut
outline. Positive x is right and positive y is up, as in the preview. The SVG
exporter converts to SVG's downward-positive y axis.

``step(p, length, angle)`` measures degrees clockwise from positive y:
0 is up, 90 is right, and -90 is left. All trigonometry uses degrees.

Each layer consists of triangles A-BL-CL and A-BR-CR. Capitalized names here
correspond to lowercase point variables in the code; ``acl``, for example,
is the length A-CL. The schematic shows straight chords, not curve bowing:

    CL                               CR
      \                             /
       \      diagonal creases     /
        \                         /
         BL----------A----------BR
               cross creases

BL, A, and BR share a height. CL and CR share a higher height. The outer
sides BL-CL and BR-CR follow the left/right side directions. CL-CR becomes
the next layer's cross span; it is not a cross crease emitted by this layer.
A is the meeting point of the two triangles, not necessarily the midpoint
of BL-BR or a point on a fixed vertical centerline.

Solving one layer
-----------------
Write L/R for ``central_left/right_degrees`` and sL/sR for
``spirality_left/right_degrees`` (``left``, ``right``, ``sal``, ``sar``).
The triangle angles are:

                    at A       at B        at C
    left triangle   sL         90 + L      90 - L - sL
    right triangle  sR         90 + R      90 - R - sR

The Law of Sines gives:

    abl = acl * sin(cl_angle) / sin(90 + L)
    abr = acr * sin(cr_angle) / sin(90 + R)

Two constraints determine the lengths: ``abl + abr = width`` and equal
rise on both sides, ``acl * sin(sL) = acr * sin(sR)``. Thus
``acl = acr * sin(sR) / sin(sL)``. Substitution into the width equation
gives the numerator/denominator calculation below. This is why unequal
spirality angles can still produce a horizontal next cross span.

After locating A along BL-BR, CL goes left/up from A and CR goes right/up.
For rise h, the next width is ``width + h * (tan(L) + tan(R))``. The next
iteration takes CL and CR as its new BL and BR. There are ``layers`` crease
layers plus one geometry-only iteration to locate the final cut outline.

Parameters and shape
--------------------
* ``initial_width`` sets the first BL-BR span. The initial tip triangle has
  apex (0, 0), apex angle L+R, and side rays -L and R from positive y.
  ``cut_tip`` removes this apex from the outline; when false, a separate
  ``tip_color`` crease connects it to the first layer's A.
* The central angles control the side slopes and initial tip (protoconch).
  A smaller sum makes a longer initial tip relative to its width. Unequal
  angles make the outline asymmetric and can contribute to coil height.
* The spirality angles control diagonal slopes, layer rise, and width
  growth. Increasing either at fixed central angles increases the rise
  relative to the current width. With final sizing held fixed, faster
  growth makes the initial tip smaller relative to the whole pattern.
  The design's folding convention associates sR < sL with dextral
  (right-handed) shells and sL < sR with sinistral (left-handed) shells;
  these are folding expectations, not a simulated result.
* ``angle_growth`` multiplies both spirality angles by 1+angle_growth after
  each layer. Positive values accelerate growth; negative values reduce
  it. This setting is available only for the turbinator model. Every
  iteration, including the final outline pass, must retain valid angles:
  0 < sL < 90-L and 0 < sR < 90-R. Central angles are nonnegative, each
  below 90, and their sum must be positive (with numerical safety margins).
* ``curve_scale=1`` gives straight creases. Otherwise ``curved(p, q, s)``
  uses the quadratic control point (p+q)/(2*s), converted exactly to a
  cubic Bezier. Values below 1 move the control point away from the
  origin; values above 1 move it toward the origin. Endpoints stay fixed.
  This is an origin-dependent bow, not a constant perpendicular offset.
  Cross creases are split at A when curved; the two pieces need not have
  matching tangents. Reversing endpoints does not change the curve shape.
* ``row_gap`` leaves an uncreased horizontal strip between successive rows.
  Its height is this nonnegative fraction of the preceding row's AB chord
  width (the mean of A-BL and A-BR for asymmetric shells). For a symmetric
  full or half-shell, this is one triangle's AB, not the full BL-BR span.
  Rows are translated after making their curves, preserving their shapes.
  Actual curve bounds determine the clearance; zero retains the original
  construction. Body sides remain straight between the initial corners and
  the moved end corners (or kite anchors); export clips creases to those
  cuts. With ``cut_tip=true``, the narrow cut extends beyond the smallest
  row by the same fraction of its AB width, leaving an uncreased end strip.
  No strip is added beyond the largest row. Conch end pleats retain their
  original size; ``cut_tip=false`` keeps the existing tip and slit.

Creases and end treatments
-------------------------
``cross_color`` (red by default) follows BL-A-BR. ``diagonal_color`` (blue)
follows A-CL and A-CR. Changing the order of ``edges`` changes traversal,
not their positions. Moving the cross above the diagonals would require
changing its endpoints and checking connections to adjacent layers.

Both models use the same triangle calculation. Turbinator can replace its
straight final cut with a pointed kite: ``kite_layers=k`` selects the BL/BR
corners at the start of the last k crease layers and connects them through
the midpoint of the final CL-CR span. Zero disables this treatment. It
changes the outline, not the generated creases; clipping happens later.

For a nautilus half-shell, ``half_shell`` keeps the right half of a symmetric
Turbinator, cutting along x=0. Both pairs of angles must match. Curves and
growth use the same construction as the full shell, including its kite end.
The center cut replaces the tip slit when the initial tip is retained.

Conch instead supports an extended pleated end. ``bottom_extension`` is
a multiplier of the distance from the initial BR to the final CL, not a
physical length or a fraction of the final width. It offsets final CL/CR
in positive y. ``bottom_pleats`` inserts that many interior stations across
the width, with spacing width/(bottom_pleats+1). A red zigzag alternates
between the attachment edge and the outer edge; blue bisectors run from
the attachment-edge peaks to the outer edge. These assignments are fixed,
independent of the body's colors. An odd station count gives complete
triangular pleats; an even count leaves a final red segment on the outer
cut edge, which the project pipeline removes during clipping. Despite the
name "bottom", this extension is at the positive-y end in the preview.
"""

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
    """Return crease strokes, a closed outline, and per-layer angle notes.

    ``settings`` is the pattern.elecia_shells table. The family dispatcher
    selects ``conch`` from its model field. Validate that model's settings
    here; physical sizing, clipping, and SVG export belong to the caller.
    """
    allowed = {
        "model",
        "central_left_degrees",
        "central_right_degrees",
        "spirality_left_degrees",
        "spirality_right_degrees",
        "layers",
        "initial_width",
        "curve_scale",
        "row_gap",
        "cut_tip",
        "cross_color",
        "diagonal_color",
        "tip_color",
    }
    allowed |= (
        {"bottom_extension", "bottom_pleats"}
        if conch
        else {"kite_layers", "angle_growth", "half_shell"}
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
    half = boolean(settings.get("half_shell", False), "half_shell")
    if half and (left != right or sal != sar):
        raise ValueError("half_shell requires equal left/right central and spirality angles")
    n = layers(settings, 15)
    width = positive(settings.get("initial_width", 1), "initial_width")
    scale = positive(settings.get("curve_scale", 0.95), "curve_scale")
    row_gap = number(settings.get("row_gap", 0), "row_gap")
    if row_gap < 0:
        raise ValueError("row_gap must be nonnegative")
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
    # Seed the tip triangle. Both B points have the same y coordinate.
    a = np.zeros(2)
    br = step(a, width * sin(90 - left) / sin(left + right), right)
    bl = step(a, width * sin(90 - right) / sin(left + right), -left)
    vertices = [br.copy(), bl.copy()] if cut_tip else [br.copy(), a, bl.copy()]
    if half:
        vertices = [br.copy(), (bl + br) / 2 if cut_tip else a]
    previous = a
    kite_left, kite_right = bl, br
    strokes = []
    notes = []
    shift = np.zeros(2)
    previous_top = gap = 0.0
    narrow_cut_y = None
    for i in range(n + 1):
        if not 1e-6 < sal < 90 - left - 1e-6:
            raise ValueError("Left spirality must stay between 0 and 90-caL")
        if not 1e-6 < sar < 90 - right - 1e-6:
            raise ValueError("Right spirality must stay between 0 and 90-caR")
        positive(width, "layer width")
        cl_angle, cr_angle = 90 - left - sal, 90 - right - sar
        # Solve abl + abr = width with acl*sin(sal) = acr*sin(sar).
        # The sine-rule factors are expanded to avoid nested fractions.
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
            # This extra pair of C points shapes the end, without folds.
            break
        label = f"shell layer {i + 1}"
        if half:
            edges = [(a, br, cross), (a, cr, diagonal)]
        elif conch:
            # Traverse each diagonal toward A; endpoints set its geometry.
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
        row = [
            Stroke([curved(start, end, scale)], assignment, label=label)
            for start, end, assignment in edges
        ]
        if row_gap:
            boxes = [stroke.segments[0].bounds() for stroke in row]
            if i:
                shift[1] = previous_top + gap - min(box[0, 1] for box in boxes)
            previous_top = max(box[1, 1] for box in boxes) + shift[1]
            gap = row_gap * (abl + abr) / 2
            if i == 0 and cut_tip:
                narrow_cut_y = min(box[0, 1] for box in boxes) - gap
            row = [stroke.transformed(offset=shift) for stroke in row]
        strokes.extend(row)
        if i == n - kite:
            # Anchor the kite at the start of the last kite crease layers.
            kite_left, kite_right = bl + shift, br + shift
        if not cut_tip and not half and i == 0:
            strokes.append(Stroke([line(previous, a)], tip_color, label="tip"))
        bl, br = cl, cr  # The next layer starts at this layer's upper span.
        width = float(np.linalg.norm(cr - cl))
        previous = a
        notes.append(f"# shell layer {i+1}: saL={sal:g}, saR={sar:g}")
        sal *= 1 + growth
        sar *= 1 + growth

    # Compute end proportions before translating so gaps only move the end.
    height = extension * float(np.linalg.norm(vertices[0] - cl))
    cl, cr = cl + shift, cr + shift
    if narrow_cut_y is not None:
        # Continue the straight body sides down to the new narrow cut.
        # Keeping the rows fixed preserves their shapes and between-row gaps.
        corners = [(0, kite_right if kite else cr, right)]
        if half:
            vertices[1] = np.array([vertices[1][0], narrow_cut_y])
        else:
            corners.append((1, kite_left if kite else cl, -left))
        for index, end, angle in corners:
            start = vertices[index]
            delta = end - start
            # A kite covering every row starts at the initial corner, so
            # its new short body side follows the original central angle.
            slope = (delta[0] / delta[1] if abs(delta[1]) > 1e-9
                     else sin(angle) / sin(90 - angle))
            vertices[index] = np.array([
                start[0] + (narrow_cut_y - start[1]) * slope,
                narrow_cut_y,
            ])
        if vertices[0][0] <= vertices[1][0]:
            raise ValueError("row_gap extends the narrow cut past the shell tip; reduce row_gap")
    # Connect the initial and end corners directly, keeping the body cuts
    # straight across row gaps. The project pipeline clips creases to them.
    if conch and extension:
        # Extend upward from the final span; keep the body creases intact.
        extend_left, extend_right = step(cl, height, 0), step(cr, height, 0)
        vertices.extend([cl, extend_left, extend_right, cr])
        spacing = float(np.linalg.norm(cr - cl)) / (pleats + 1)
        last = extend_left
        for i in range(pleats):
            # "top" is on the attachment edge; "bottom" has greater y.
            top = step(cl, (i + 1) * spacing, 90)
            bottom = step(top, height, 0)
            end = top if i % 2 == 0 else bottom
            strokes.append(
                Stroke(
                    [line(last, end)],
                    "red",
                    label="conch bottom",
                )
            )
            if i % 2 == 0:
                strokes.append(
                    Stroke([line(top, bottom)], "blue", label="conch bottom")
                )
            last = end
        strokes.append(
            Stroke(
                [line(last, extend_right)],
                "red",
                label="conch bottom",
            )
        )
    elif kite:
        middle = step(cl, float(np.linalg.norm(cr - cl)) / 2, 90)
        vertices.extend([middle, kite_right] if half else [kite_left, middle, kite_right])
    else:
        vertices.extend([(cl + cr) / 2, cr] if half else [cl, cr])
    return strokes, outline(vertices), notes
