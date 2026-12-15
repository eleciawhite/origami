"""Notebook migration checks and sine fitting/phase/clipping regressions."""

import json
import math
from pathlib import Path

import numpy as np
import pytest

from creasegen_core import build_project, load_config
from creasegen_core.geometry import rotation
from creasegen_core.generators.kernels import Kernel
from creasegen_core.generators.katetess import expand_pattern, interpret_tess
from creasegen_core.generators.yoshi import sine_segments, yoshimura_sines

BASE = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
REFERENCE = json.loads(
    (FIXTURES / "lang_yoshi_legacy.json").read_text(encoding="utf-8")
)


@pytest.mark.parametrize(
    "path",
    sorted((BASE / "patterns/lang_tiling").glob("*.toml")),
    ids=lambda p: p.stem,
)
def test_straight_tilings_match_original_notebook(path):
    config = load_config(path)
    kernel = Kernel(width=1, height=1)
    expanded = expand_pattern(config["pattern"], kernel, 1e-6)
    strokes = [
        stroke
        for stroke in interpret_tess(config["name"], expanded, kernel)
        if stroke.segments
    ]
    with np.load(FIXTURES / "lang_yoshi_legacy.npz") as reference:
        colors = REFERENCE[path.stem]
        assert len(strokes) == len(colors)
        for i, (stroke, color) in enumerate(zip(strokes, colors)):
            assert stroke.color[0] == color[0]
            assert all(len(s.points) == 2 for s in stroke.segments)
            old = reference[f"{path.stem}_{i:03}"]
            finite = np.isfinite(old).all(axis=1)
            valid = finite[:-1] & finite[1:]
            a, b = old[:-1][valid], old[1:][valid]
            delta = b - a
            denom = np.maximum(np.sum(delta * delta, axis=1), 1e-30)
            for segment in stroke.segments:
                for t in (0.0, 0.5, 1.0):
                    point = segment.at(t)
                    projection = np.sum((point - a) * delta, axis=1) / denom
                    u = np.clip(projection, 0, 1)
                    distance = np.linalg.norm(
                        a + u[:, None] * delta - point, axis=1
                    ).min()
                    # Notebook endpoints stop at (N-1)/N and gaps at (N-2)/N.
                    # Full endpoints align the grid; drift accumulates by row.
                    assert distance < 0.05, (path.stem, i, distance)


@pytest.mark.parametrize(
    "name",
    [
        "single_10",
        "single_34",
        "stacked_10",
        "straight_60",
        "acorns",
        "straight_20",
        "shifting_lengths",
        "shifting_straight",
    ],
)
def test_sines_match_original_notebook_samples(name):
    config = load_config(BASE / f"patterns/yoshi_sines/{name}.toml")
    settings = dict(config["pattern"]["yoshimura_sines"])
    # Reference points are captured before the notebook's plotting-only xlim.
    settings["crop_to_last_row"] = False
    strokes, _ = yoshimura_sines(settings, 1e-6)
    with np.load(FIXTURES / "lang_yoshi_legacy.npz") as reference:
        assert len(strokes) == len(REFERENCE[name])
        for i, stroke in enumerate(strokes):
            old = reference[f"{name}_{i:03}"]
            assert stroke.color[0] == REFERENCE[name][i][0]
            new = []
            n = len(stroke.segments)
            for t in np.linspace(0, 1, len(old)):
                index = min(int(t * n), n - 1)
                new.append(stroke.segments[index].at(t * n - index))
            errors = np.linalg.norm(np.array(new) - old, axis=1)
            assert errors.max() <= 1.01e-6


@pytest.mark.parametrize("frequency", [-3.0, 0.0, 0.5, 12.0])
def test_sine_error_bound_after_physical_scale_and_rotation(frequency):
    scale, tolerance = 200.0, 0.05
    matrix = rotation(37) * scale
    pieces = sine_segments(-1.2, 7.0, 0.4, frequency, tolerance / scale)
    for piece in pieces:
        for t in np.linspace(0, 1, 41):
            point = piece.at(t)
            exact = [point[0], 0.4 * math.sin(frequency * point[0])]
            assert np.linalg.norm(matrix @ (point - exact)) <= tolerance
    for first, second in zip(pieces, pieces[1:]):
        np.testing.assert_allclose(first.end, second.start, atol=1e-12)


def test_phase_alignment_handles_zero_start_and_retains_diagonal_frequency():
    settings = dict(
        length=2 * math.pi,
        rows=2,
        frequency=2.0,
        amplitude=0.3,
        angle_degrees=35,
        starts=[0.0, 0.7],
        align_starts=True,
        normalize=True,
    )
    strokes, _ = yoshimura_sines(settings, 1e-7)
    assert {s.color for s in strokes} == {"red", "blue"}
    row_height = settings["length"] * math.tan(math.radians(35))
    for row, start in enumerate(settings["starts"]):
        offset = row * 4
        end = offset + 4
        horizontal, _, up, down = strokes[offset:end]
        np.testing.assert_allclose(
            horizontal.segments[0].start,
            [0.0, row * row_height + 0.3 * math.sin(2 * start)],
            atol=1e-12,
        )
        diagonal_frequency = 2 / math.cos(math.radians(35))
        anchor_y = 0.3 * math.sin(diagonal_frequency * start)
        for stroke, angle in ((up, 35), (down, -35)):
            inverse = rotation(-angle)
            origin = np.array([0.0, row * row_height + anchor_y])
            for segment in stroke.segments:
                for t in (0.0, 0.5, 1.0):
                    local = inverse @ (segment.at(t) - origin)
                    x, y = local + (start, anchor_y)
                    expected = 0.3 * math.sin(diagonal_frequency * x)
                    assert abs(y - expected) < 1e-7


def test_notebook_viewport_is_real_clipping_and_keeps_beziers():
    config = load_config(BASE / "patterns/yoshi_sines/shifting_lengths.toml")
    settings = config["pattern"]["yoshimura_sines"]
    strokes, _ = yoshimura_sines(settings, 1e-5)
    left = (settings["rows"] - 1) * settings["start_step"]
    right = left + settings["length"] + settings["length_step"]
    assert any(len(s.points) == 4 for row in strokes for s in row.segments)
    for row in strokes:
        for segment in row.segments:
            box = segment.bounds()
            assert box[0, 0] >= left - 1e-8
            assert box[1, 0] <= right + 1e-8


@pytest.mark.parametrize(
    "changes",
    [
        {"angle_degrees": 0},
        {"angle_degrees": 90},
        {"angle_degrees": True},
        {"length": 0},
        {"length_step": -100},
        {"rows": 0},
        {"rows": 1.5},
        {"frequency": float("inf")},
        {"amplitude": float("nan")},
        {"normalize": "yes"},
        {"align_starts": 1},
        {"crop_to_last_row": "no"},
        {"starts": [0, 1]},
        {"starts": "bad"},
        {"starts": [0], "start": 0},
        {"frequncy": 2},
        {"frequency": 1e100},
    ],
)
def test_invalid_sine_configurations_are_rejected(changes):
    with pytest.raises(ValueError):
        build_project({"pattern": {"yoshimura_sines": changes}})


@pytest.mark.parametrize(
    "config",
    [
        {"pattern": {"yoshimura_sines": {}, "lines": ["red A"]}},
        {"pattern": {"yoshimura_sines": {}, "operations": []}},
        {"kernel": {}, "pattern": {"yoshimura_sines": {}}},
        {"pattern": {"yoshimura_sines": []}},
    ],
)
def test_ambiguous_generator_settings_are_rejected(config):
    with pytest.raises(ValueError):
        build_project(config)
