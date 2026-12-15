"""Analytic Yoshimura sine lattices migrated from YoshiSines.ipynb."""

import math
from typing import Any

import numpy as np

from ..geometry import Segment, Stroke, clip_segment, rotation
from ..validation import color_name, count, number, only_keys


def sine_segments(
    start: float,
    length: float,
    amplitude: float,
    frequency: float,
    tolerance: float,
) -> list[Segment]:
    """Fit sin(frequency*x) with a fourth-derivative Hermite error bound."""
    if tolerance <= 0 or length <= 0:
        raise ValueError("Sine length and fitting tolerance must be positive")
    end = start + length
    if not all(
        math.isfinite(v)
        for v in (start, end, amplitude, frequency, tolerance, frequency * end)
    ):
        raise ValueError("Sine parameters must give finite coordinates")
    if amplitude == 0 or frequency == 0:
        return [Segment(np.array([[start, 0.0], [end, 0.0]]))]
    # |y''''| <= |amplitude| * frequency**4; error <= bound * dx**4 / 384.
    error_factor = (abs(amplitude) / tolerance / 384) ** 0.25
    estimate = length * abs(frequency) * error_factor
    if not math.isfinite(estimate) or estimate > 10000:
        raise ValueError(
            "Sine is too detailed; reduce frequency or raise tolerance",
        )
    pieces = max(1, math.ceil(estimate))
    xs = np.linspace(start, end, pieces + 1)
    result = []
    for a, b in zip(xs, xs[1:]):
        dx = (b - a) / 3
        ya = amplitude * math.sin(frequency * a)
        yb = amplitude * math.sin(frequency * b)
        da = amplitude * frequency * math.cos(frequency * a)
        db = amplitude * frequency * math.cos(frequency * b)
        result.append(
            Segment(
                np.array(
                    [
                        [a, ya],
                        [a + dx, ya + dx * da],
                        [b - dx, yb - dx * db],
                        [b, yb],
                    ]
                )
            )
        )
    return result


def yoshimura_sines(
    settings: dict[str, Any], tolerance: float
) -> tuple[list[Stroke], list[str]]:
    """Build horizontal and rotated sine pairs from notebook parameters."""
    ctx = "pattern.yoshimura_sines"
    only_keys(
        settings,
        {
            "length",
            "length_step",
            "rows",
            "start",
            "start_step",
            "starts",
            "frequency",
            "angle_degrees",
            "amplitude",
            "normalize",
            "align_starts",
            "crop_to_last_row",
            "horizontal_color",
            "diagonal_color",
        },
        ctx,
    )
    rows = count(settings.get("rows", 1), ctx + ".rows")
    length = number(settings.get("length", 2 * math.pi), ctx + ".length")
    step = number(settings.get("length_step", 0), ctx + ".length_step")
    frequency = number(settings.get("frequency", 1), ctx + ".frequency")
    amplitude = number(settings.get("amplitude", 0.25), ctx + ".amplitude")
    angle = number(settings.get("angle_degrees", 30), ctx + ".angle_degrees")
    if not 0 < angle < 90:
        raise ValueError(ctx + ".angle_degrees must be between 0 and 90")
    normalize = settings.get("normalize", True)
    align = settings.get("align_starts", False)
    crop = settings.get("crop_to_last_row", False)
    if not all(isinstance(v, bool) for v in (normalize, align, crop)):
        raise ValueError(
            "normalize, align_starts, crop_to_last_row must be bool",
        )
    if "starts" in settings:
        if "start" in settings or "start_step" in settings:
            raise ValueError("Use starts OR start/start_step, not both")
        starts = settings["starts"]
        if not isinstance(starts, list) or len(starts) != rows:
            raise ValueError(ctx + ".starts must contain one value per row")
        starts = [number(v, ctx + ".starts") for v in starts]
    else:
        start = number(settings.get("start", 0), ctx + ".start")
        start_step = number(settings.get("start_step", 0), ctx + ".start_step")
        starts = [start + i * start_step for i in range(rows)]
    horizontal_color = color_name(settings.get("horizontal_color", "red"))
    diagonal_color = color_name(settings.get("diagonal_color", "blue"))
    radians = math.radians(angle)
    strokes: list[Stroke] = []
    descriptions = []
    vertical_offset = 0.0
    segment_count = 0
    last_start, last_length = 0.0, 0.0
    for i, start in enumerate(starts):
        row_length = length + (rows - i) * step
        diagonal_length = row_length / math.cos(radians)
        height = row_length * math.tan(radians) / 2
        diagonal_frequency = frequency
        if normalize:
            diagonal_frequency /= math.cos(radians)
        horizontal = sine_segments(
            start,
            row_length,
            amplitude,
            frequency,
            tolerance,
        )
        diagonal = sine_segments(
            start, diagonal_length, amplitude, diagonal_frequency, tolerance
        )
        segment_count += 2 * (len(horizontal) + len(diagonal))
        if segment_count > 200000:
            raise ValueError("Sine lattice too large; reduce rows/frequency")
        x_offset = -start if align else 0.0
        for dy in (0.0, height):
            strokes.append(
                Stroke(
                    [
                        s.transformed(offset=(x_offset, vertical_offset + dy))
                        for s in horizontal
                    ],
                    horizontal_color,
                    label=f"row {i + 1}: horizontal",
                )
            )
        origin = diagonal[0].start
        for degrees in (angle, -angle):
            matrix = rotation(degrees)
            offset = origin - matrix @ origin + (x_offset, vertical_offset)
            strokes.append(
                Stroke(
                    [s.transformed(matrix, offset) for s in diagonal],
                    diagonal_color,
                    label=f"row {i + 1}: diagonal {degrees:g}",
                )
            )
        descriptions.append(
            f"# yoshimura_sines row {i + 1}: start={start:g}, "
            f"length={row_length:g}, vertical_offset={vertical_offset:g}"
        )
        vertical_offset += 2 * height
        last_start, last_length = start + x_offset, row_length
    if crop:
        # Turn the notebook's visual xlim into actual clipped geometry.
        box = ((last_start, -math.inf), (last_start + last_length, math.inf))
        strokes = [
            Stroke(
                [
                    part
                    for segment in stroke.segments
                    for part in clip_segment(segment, box)
                ],
                stroke.color,
                label=stroke.label,
            )
            for stroke in strokes
        ]
        strokes = [s for s in strokes if s.segments]
    return strokes, descriptions
