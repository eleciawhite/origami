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

Fuse ammonites use this same construction with equal left/right angles
and straight creases. Their central angle is L+R with L=R.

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
  ``tip_color`` crease connects it to the first layer's A. ``tip_crease=false``
  omits this slit. Optional ``tip_height`` sets the apex below the initial
  span midpoint, measured as a positive fraction of ``initial_width``;
  omitting it uses the apex determined by the central angles. ``tip_height="auto"`` intersects
  diagonals below the span using the spirality angles, giving 0.5*tan(s)
  times the width for symmetric shells.
* ``central_angle_degrees`` supplies half its value to each side;
  ``spirality_degrees`` supplies its full value to each side. Explicit
  left/right settings override the corresponding shared value. Without
  shared values, the central 15/15 and spirality 12/15 defaults apply.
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
* ``curve_scale=1`` (the default) gives straight creases. Otherwise ``curved(p, q, s)``
  uses the quadratic control point (p+q)/(2*s), converted exactly to a
  cubic Bezier. Values below 1 move the control point away from the
  origin; values above 1 move it toward the origin. Endpoints stay fixed.
  This is an origin-dependent bow, not a constant perpendicular offset.
  Cross creases are split at A when curved; the two pieces need not have
  matching tangents. Reversing endpoints does not change the curve shape.
* ``spacing_multiplier`` scales vertical row advance from the seed tip while
  preserving row shapes. Values below 1 compress rows, above 1 separate them.
  Outer crease ends continue along the same curve to meet the straight cut;
  the project pipeline clips any portions beyond the outline.
  It scales baseline distances, including the final outline construction;
  clearance between curved creases depends on their shape.
* ``centerline`` adds a straight crease in ``cross_color`` from the tip or
  narrow cut to the final span midpoint, replacing the short slit. It requires
  symmetric angles, crosses any blank strips, and is omitted for half-shells
  where the center is already a cut.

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
from ...polygon import contains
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


def _extend_to_outline(segment, polygon, extend_start, extend_end):
    """Continue a crease's polynomial to the first boundary beyond either end."""
    extend_start = extend_start and contains(segment.start, polygon, include_boundary=False)
    extend_end = extend_end and contains(segment.end, polygon, include_boundary=False)
    if not (extend_start or extend_end):
        return segment
    crossings = []
    for a, b in zip(polygon, polygon[1:]):
        delta = b - a
        length = float(np.linalg.norm(delta))
        if length < 1e-12:
            continue
        normal = np.array([-delta[1], delta[0]]) / length
        coefficients = normal[0]*segment.coefficients(0) + normal[1]*segment.coefficients(1)
        coefficients[-1] -= normal @ a
        # Degree elevation can leave roundoff in the cubic coefficient.
        threshold = 1e-12 * np.max(np.abs(coefficients))
        while len(coefficients) > 1 and abs(coefficients[0]) <= threshold:
            coefficients = coefficients[1:]
        for root in np.roots(coefficients):
            if abs(root.imag) > 1e-8:
                continue
            t = float(root.real)
            along = float((segment.at(t)-a) @ delta) / length**2
            if -1e-9 <= along <= 1+1e-9:
                crossings.append(t)
    start = max(t for t in crossings if t < 0) if extend_start else 0
    end = min(t for t in crossings if t > 1) if extend_end else 1
    return segment.portion(start, end)


def generate(settings: dict[str, Any], conch: bool = False) -> Result:
    """Return crease strokes, a closed outline, and per-layer angle notes.

    ``settings`` is the pattern.elecia_shells table. The family dispatcher
    selects ``conch`` from its model field. Validate that model's settings
    here; physical sizing, clipping, and SVG export belong to the caller.
    """
    allowed = {
        "model",
        "central_angle_degrees",
        "central_left_degrees",
        "central_right_degrees",
        "spirality_degrees",
        "spirality_left_degrees",
        "spirality_right_degrees",
        "layers",
        "initial_width",
        "curve_scale",
        "spacing_multiplier",
        "cut_tip",
        "tip_height",
        "tip_crease",
        "centerline",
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
    central = number(settings.get("central_angle_degrees", 30), "central_angle_degrees")
    left = number(settings.get("central_left_degrees", central / 2), "central_left")
    right = number(settings.get("central_right_degrees", central / 2), "central_right")
    if not 0 <= left < 90 or not 0 <= right < 90 or left + right < 1e-6:
        raise ValueError("Central angles must be in [0,90) with positive sum")
    spiral = number(settings.get("spirality_degrees", 15), "spirality_degrees")
    sal = number(
        settings.get("spirality_left_degrees", spiral if "spirality_degrees" in settings else 12),
        "spirality_left",
    )
    sar = number(
        settings.get("spirality_right_degrees", spiral),
        "spirality_right",
    )
    half = boolean(settings.get("half_shell", False), "half_shell")
    centerline = boolean(settings.get("centerline", False), "centerline")
    if (half or centerline) and (left != right or sal != sar):
        raise ValueError("half_shell and centerline require equal left/right central and spirality angles")
    n = layers(settings, 15)
    width = positive(settings.get("initial_width", 1), "initial_width")
    scale = positive(settings.get("curve_scale", 1), "curve_scale")
    spacing = positive(settings.get("spacing_multiplier", 1), "spacing_multiplier")
    cut_tip = boolean(settings.get("cut_tip", True), "cut_tip")
    tip_crease = boolean(settings.get("tip_crease", True), "tip_crease")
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
    if settings.get("tip_height") == "auto":
        if not 0 < sal < 90 or not 0 < sar < 90:
            raise ValueError("Automatic tip height needs spirality angles between 0 and 90")
        # Intersect the diagonals below the seed span; symmetric height is w*tan(s)/2.
        a = step(bl, width * sin(sar) / sin(sal + sar), 90 + sal)
    elif "tip_height" in settings:
        a = (bl + br) / 2 - [0, width * positive(settings["tip_height"], "tip_height")]
    vertices = [br.copy(), bl.copy()] if cut_tip else [br.copy(), a, bl.copy()]
    if half:
        vertices = [br.copy(), (bl + br) / 2 if cut_tip else a]
    previous = a
    kite_left, kite_right = bl, br
    strokes = []
    outer_ends = []
    notes = []
    shift = np.array([0., (spacing - 1) * (bl[1] - a[1])])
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
        if spacing != 1:
            row = [stroke.transformed(offset=shift) for stroke in row]
        strokes.extend(row)
        if spacing != 1:
            outer_ends.extend((stroke, start is not a, end is not a)
                              for stroke, (start, end, _) in zip(row, edges))
        if i == n - kite:
            # Anchor the kite at the start of the last kite crease layers.
            kite_left, kite_right = bl + shift, br + shift
        if not cut_tip and not half and tip_crease and not centerline and i == 0:
            strokes.append(Stroke([line(previous, a + shift)], tip_color, label="tip"))
        # Advance the following row (including the final outline pass).
        shift[1] += (spacing - 1) * (cr[1] - a[1])
        bl, br = cl, cr  # The next layer starts at this layer's upper span.
        width = float(np.linalg.norm(cr - cl))
        previous = a
        notes.append(f"# shell layer {i+1}: saL={sal:g}, saR={sar:g}")
        sal *= 1 + growth
        sar *= 1 + growth

    # Compute end proportions before translating so gaps only move the end.
    height = extension * float(np.linalg.norm(vertices[0] - cl))
    cl, cr = cl + shift, cr + shift
    # Connect the initial and end corners directly, keeping the body cuts straight.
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
    if centerline and not half:
        start = (vertices[0] + vertices[1]) / 2 if cut_tip else vertices[1]
        strokes.append(Stroke([line(start, (cl + cr) / 2)], cross, label="shell centerline"))
    polygon = outline(vertices)
    for stroke, extend_start, extend_end in outer_ends:
        stroke.segments[0] = _extend_to_outline(
            stroke.segments[0], polygon, extend_start, extend_end)
    return strokes, polygon, notes
