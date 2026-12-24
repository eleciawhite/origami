"""Independent reference geometry and exact curved shell export checks."""

from collections import defaultdict
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from creasegen_core import build_project, load_config
from creasegen_core.export import SVG, write_svg
from creasegen_core.generators.elecia_shells import elecia_shells
from creasegen_core.generators.elecia_shells.common import quadratic
from creasegen_core.geometry import Segment, Stroke, clip_segment
from creasegen_core.polygon import boundary_polygon, contains

FIXTURES = Path(__file__).parent / "fixtures"
REFERENCE = json.loads((FIXTURES / "elecia_shells_reference.json").read_text())
# Archived nautilus half-shell captures retain their old model identifier.
CASES = {
    name: case for name, case in REFERENCE["cases"].items()
    if case["settings"]["model"] != "lommel"
}


def legacy_segments(vertices, codes):
    """Decode original Matplotlib paths without importing Matplotlib."""
    if not len(codes):
        codes = [1] + [2] * (len(vertices) - 1)
    i = 0
    result = []
    while i < len(codes):
        code = codes[i]
        if code == 1:
            current = first = vertices[i]
            i += 1
        elif code == 2:
            result.append(Segment([current, vertices[i]]))
            current = vertices[i]
            i += 1
        elif code == 3:
            result.append(quadratic(current, vertices[i], vertices[i + 1]))
            current = vertices[i + 1]
            i += 2
        elif code == 4:
            end = i + 3
            result.append(Segment([current, *vertices[i:end]]))
            current = vertices[i + 2]
            i += 3
        elif code == 79:
            if np.linalg.norm(current - first) > 1e-10:
                result.append(Segment([current, first]))
            current = first
            i += 1
        else:
            raise AssertionError(code)
    return result


def endpoint_key(segment):
    a = tuple(np.round(segment.start, 8))
    b = tuple(np.round(segment.end, 8))
    return tuple(sorted([a, b]))


def assert_same_geometry(new, old):
    reverse = np.linalg.norm(new.start - old.end) < 1e-8
    if len(new.points) == 2:
        delta = new.end - new.start
        denom = float(delta @ delta)
        for t in np.linspace(0, 1, 21):
            p = old.at(t)
            u = float((p - new.start) @ delta) / denom if denom else 0
            np.testing.assert_allclose(p, new.start + u * delta, atol=1e-9)
            assert -1e-9 <= u <= 1 + 1e-9
    else:
        for t in np.linspace(0, 1, 21):
            np.testing.assert_allclose(
                new.at(1 - t if reverse else t), old.at(t), atol=1e-9
            )


@pytest.mark.parametrize("model", ["turbinator", "conch"])
@pytest.mark.parametrize("overrides", [{}, {"central_left_degrees": 10, "spirality_right_degrees": 20}])
def test_shared_angles_match_explicit_sides_and_default_to_straight(model, overrides):
    short = {"model": model, "layers": 3, "central_angle_degrees": 40, "spirality_degrees": 15, **overrides}
    explicit = {
        "model": model, "layers": 3, "curve_scale": 1,
        "central_left_degrees": 20, "central_right_degrees": 20,
        "spirality_left_degrees": 15, "spirality_right_degrees": 15, **overrides,
    }
    actual, boundary, notes = elecia_shells(short)
    expected, old_boundary, old_notes = elecia_shells(explicit)
    np.testing.assert_array_equal(boundary, old_boundary)
    assert notes == old_notes
    assert len(actual) == len(expected)
    for new, old in zip(actual, expected):
        assert new.color == old.color
        assert len(new.segments[0].points) == 2
        np.testing.assert_array_equal(new.segments[0].points, old.segments[0].points)


@pytest.mark.parametrize("left,right", [(10, 10), (15, 15), (10, 25)])
def test_auto_tip_follows_spirality_angles(left, right):
    _, outline, _ = elecia_shells({
        "spirality_left_degrees": left, "spirality_right_degrees": right,
        "cut_tip": False, "tip_height": "auto", "initial_width": 2, "layers": 2,
    })
    br, tip, bl = outline[:3]
    height = bl[1] - tip[1]
    assert height > 0
    assert height / (tip[0] - bl[0]) == pytest.approx(np.tan(np.deg2rad(left)))
    assert height / (br[0] - tip[0]) == pytest.approx(np.tan(np.deg2rad(right)))


@pytest.mark.parametrize("setting", ["central_angle_degrees", "spirality_degrees"])
@pytest.mark.parametrize("value", [True, float("nan"), 180])
def test_shared_angles_reject_invalid_values(setting, value):
    with pytest.raises(ValueError):
        elecia_shells({setting: value})


@pytest.mark.parametrize("name", CASES)
def test_shell_geometry_matches_independent_original_functions(name):
    strokes, outline, _ = elecia_shells(CASES[name]["settings"])
    new = [s for stroke in strokes for s in stroke.segments]
    with np.load(FIXTURES / "elecia_shells_reference.npz") as reference:
        old_outline = reference[name + "_outline"]
        if not np.array_equal(old_outline[0], old_outline[-1]):
            old_outline = np.vstack([old_outline, old_outline[0]])
        if name == "alicorn":
            # The sides and tip stay fixed; the broad end is now curved.
            vertices = [s.start for s in outline.segments[:-3]]
            vertices.append(outline.segments[-3].start)
            np.testing.assert_allclose(vertices, old_outline[:-3], atol=1e-9)
        else:
            np.testing.assert_allclose(outline, old_outline, atol=1e-9)
        old = []
        case = CASES[name]
        if case["sampled"]:
            for i in range(case["count"]):
                samples = reference[f"{name}_line_{i:03}"]
                # Recover the quadratic handle from the exact midpoint.
                mid = samples[len(samples) // 2]
                control = 2 * mid - (samples[0] + samples[-1]) / 2
                old.append(quadratic(samples[0], control, samples[-1]))
        else:
            for i in range(1, case["count"]):
                old.extend(
                    legacy_segments(
                        reference[f"{name}_path_{i:03}"],
                        reference[f"{name}_codes_{i:03}"],
                    )
                )
        assert len(new) == len(old)
        by_endpoint = defaultdict(list)
        for segment in old:
            by_endpoint[endpoint_key(segment)].append(segment)
        for segment in new:
            candidates = by_endpoint[endpoint_key(segment)]
            assert candidates, (name, segment.points)
            assert_same_geometry(segment, candidates.pop())
        assert not any(by_endpoint.values())


@pytest.mark.parametrize("name", CASES)
def test_shells_clip_real_beziers_to_outline_and_export(name, tmp_path):
    project = build_project(
        {
            "name": name,
            "pattern": {"elecia_shells": CASES[name]["settings"]},
            "boundary": {"shape": "pattern"},
            "output": {"width": "12in", "height": "12in"},
        }
    )
    assert np.isfinite(project.page).all()
    assert np.max(project.page[1] - project.page[0]) <= 304.8 + 1e-8
    boundary = next(s for s in project.strokes if s.label == "paper boundary")
    polygon = boundary_polygon(boundary, project.tolerance_mm / 4)
    np.testing.assert_allclose(polygon[0], polygon[-1])
    for stroke in project.strokes:
        if stroke is boundary:
            continue
        for segment in stroke.segments:
            for t in np.linspace(0, 1, 11):
                assert contains(segment.at(t), polygon)
    for target in ("simulator", "cricut"):
        dest = tmp_path / f"{target}.svg"
        write_svg(project, dest, target)
        paths = ET.parse(dest).findall(f".//{{{SVG}}}path")
        assert paths
        assert all(p.attrib["fill"] == "none" for p in paths)
        segments = [s for st in project.strokes for s in st.segments]
        cubic = any(len(s.points) == 4 for s in segments)
        assert any("C " in p.attrib["d"] for p in paths) == cubic
        if cubic:
            # Each original quadratic becomes one cubic, not a point stream.
            assert sum(p.attrib["d"].count("C ") for p in paths) < 250


def test_quadratic_degree_elevation_is_exact():
    a, control, b = np.array([[1, 2], [3, -4], [5, 6]])
    segment = quadratic(a, control, b)
    for t in np.linspace(0, 1, 31):
        expected = (1 - t) ** 2 * a + 2 * t * (1 - t) * control + t * t * b
        np.testing.assert_allclose(segment.at(t), expected, atol=1e-14)


@pytest.mark.parametrize("scale", [1, 0.95, 1.05])
@pytest.mark.parametrize("kite", [0, 1, 3])
@pytest.mark.parametrize("cut_tip", [False, True])
@pytest.mark.parametrize("spacing", [1, 1.7])
def test_half_shell_is_full_symmetric_shell_cut_at_center(scale, kite, cut_tip, spacing):
    settings = {
        "central_left_degrees": 25,
        "central_right_degrees": 25,
        "spirality_left_degrees": 17,
        "spirality_right_degrees": 17,
        "layers": 3,
        "initial_width": 2,
        "curve_scale": scale,
        "kite_layers": kite,
        "cut_tip": cut_tip,
        "angle_growth": 0.01,
        "spacing_multiplier": spacing,
        "cross_color": "blue",
        "diagonal_color": "red",
    }
    full, full_outline, notes = elecia_shells(settings)
    half, half_outline, half_notes = elecia_shells({**settings, "half_shell": True})
    # Independently cut the full shell's curves at x=0.
    box = np.array([[0, -np.inf], [np.inf, np.inf]])
    expected = [
        (piece, stroke.color)
        for stroke in full
        for segment in stroke.segments
        for piece in clip_segment(segment, box)
        if np.max(piece.points[:, 0]) > 1e-9
    ]
    assert len(half) == len(expected) == 2 * settings["layers"]
    for stroke, (segment, color) in zip(half, expected):
        np.testing.assert_allclose(stroke.segments[0].points, segment.points, atol=1e-12)
        assert stroke.color == color
    assert half_notes == notes
    np.testing.assert_allclose(half_outline[1:3, 0], 0, atol=1e-12)
    # The center cut halves the paper area, including both end treatments.
    def area(vertices):
        a, b = vertices[:-1], vertices[1:]
        return abs(np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1])) / 2

    assert area(half_outline) == pytest.approx(area(full_outline) / 2)
    assert np.min(half_outline[:, 0]) >= -1e-12
    np.testing.assert_array_equal(half_outline[0], half_outline[-1])
    project = build_project({
        "pattern": {"elecia_shells": {**settings, "half_shell": True}},
        "boundary": {"shape": "pattern"},
    })
    boundary = next(s for s in project.strokes if s.label == "paper boundary")
    polygon = boundary_polygon(boundary, project.tolerance_mm / 4)
    for stroke in project.strokes:
        for segment in stroke.segments:
            assert all(contains(segment.at(t), polygon) for t in np.linspace(0, 1, 11))


def test_nautilus_recipe_uses_symmetric_shell_construction():
    recipes = Path(__file__).resolve().parents[1] / "patterns" / "elecia_shells"
    half = load_config(recipes / "nautilus_halfshell.toml")["pattern"]["elecia_shells"]
    assert half["half_shell"] is True
    assert half["model"] == "turbinator"
    assert half["central_left_degrees"] == half["central_right_degrees"]
    assert half["spirality_left_degrees"] == half["spirality_right_degrees"]
    # Recipe angles, curvature and row spacing can be tuned independently.
    full, _, _ = elecia_shells({**half, "half_shell": False})
    strokes, _, _ = elecia_shells(half)
    expected = [
        piece
        for stroke in full
        for segment in stroke.segments
        for piece in clip_segment(segment, [[0, -np.inf], [np.inf, np.inf]])
        if np.max(piece.points[:, 0]) > 1e-9
    ]
    assert len(strokes) == len(expected)
    for stroke, segment in zip(strokes, expected):
        np.testing.assert_allclose(stroke.segments[0].points, segment.points, atol=1e-12)


@pytest.mark.parametrize("scale", [1, 0.8, 1.1])
@pytest.mark.parametrize("spacing", [0.75, 1.7])
@pytest.mark.parametrize("variant", [
    {"half_shell": True},
    {"kite_layers": 2, "cut_tip": False, "angle_growth": 0.02},
    {"central_left_degrees": 0, "central_right_degrees": 15,
     "spirality_left_degrees": 35, "spirality_right_degrees": 25, "kite_layers": 1},
    {"model": "conch", "central_left_degrees": 0, "central_right_degrees": 15,
     "spirality_left_degrees": 35, "spirality_right_degrees": 25},
])
def test_spacing_preserves_rows_end_treatments_and_clips_exports(
    scale, spacing, variant, tmp_path, assert_contains_curve,
):
    settings = {
        "central_left_degrees": 25, "central_right_degrees": 25,
        "spirality_left_degrees": 17, "spirality_right_degrees": 17,
        "layers": 4, "curve_scale": scale, **variant,
    }
    original, original_outline, _ = elecia_shells(settings)
    settings["spacing_multiplier"] = spacing
    spaced, outline, _ = elecia_shells(settings)
    assert len(spaced) == len(original)
    assert len(outline) == len(original_outline)
    np.testing.assert_allclose(outline[:, 0], original_outline[:, 0], atol=1e-12)
    np.testing.assert_array_equal(outline[:2], original_outline[:2])
    for before, after in zip(original, spaced):
        # Spacing translates the original curve; outer ends continue to the cut.
        old, new = before.segments[0], after.segments[0]
        if before.label == "tip":
            np.testing.assert_array_equal(new.start, old.start)
            continue
        assert after.color == before.color
        if before.label.startswith("shell layer"):
            # The seed tip is at y=0; each baseline scales from that origin.
            row = [s.segments[0] for s in original if s.label == before.label]
            baseline = min(min(s.start[1], s.end[1]) for s in row)
            expected = old.transformed(offset=[0, (spacing - 1) * baseline])
            assert_contains_curve(new, expected)
    bottom = [(a, b) for a, b in zip(original, spaced) if a.label == "conch bottom"]
    for before, after in bottom:
        end_shift = outline[-2] - original_outline[-2]
        np.testing.assert_allclose(after.segments[0].points, before.segments[0].points + end_shift)
    np.testing.assert_array_equal(outline[0], outline[-1])
    project = build_project({
        "pattern": {"elecia_shells": settings}, "boundary": {"shape": "pattern"},
    })
    boundary = next(s for s in project.strokes if s.label == "paper boundary")
    polygon = boundary_polygon(boundary, project.tolerance_mm / 4)
    for stroke in project.strokes:
        for segment in stroke.segments:
            assert all(contains(segment.at(t), polygon) for t in np.linspace(0, 1, 11))
    for target in ("simulator", "cricut"):
        destination = tmp_path / f"{target}.svg"
        write_svg(project, destination, target)
        assert ET.parse(destination).findall(f".//{{{SVG}}}path")


@pytest.mark.parametrize("model", ["turbinator", "conch"])
def test_unit_spacing_matches_default(model):
    settings = {"model": model, "layers": 3}
    original, outline, notes = elecia_shells(settings)
    spaced, spaced_outline, spaced_notes = elecia_shells({**settings, "spacing_multiplier": 1})
    np.testing.assert_array_equal(spaced_outline, outline)
    assert notes == spaced_notes
    assert len(original) == len(spaced)
    for before, after in zip(original, spaced):
        np.testing.assert_array_equal(after.segments[0].points, before.segments[0].points)


@pytest.mark.parametrize("half", [False, True])
@pytest.mark.parametrize("kite", [0, 1])
def test_spacing_separates_single_row_from_narrow_cut(half, kite):
    settings = {"layers": 1, "spirality_degrees": 15, "half_shell": half,
                "kite_layers": kite, "spacing_multiplier": 1.5}
    project = build_project({
        "pattern": {"elecia_shells": settings}, "boundary": {"shape": "pattern"},
    })
    boundary = next(s for s in project.strokes if s.label == "paper boundary")
    floor = min(s.bounds()[0, 1] for s in boundary.segments)
    first_fold = min(s.bounds()[0, 1] for stroke in project.strokes
                     if stroke is not boundary for s in stroke.segments)
    assert first_fold > floor


@pytest.mark.parametrize("spacing", [0.75, 1, 1.71])
@pytest.mark.parametrize("scale", [0.8, 1, 1.1])
@pytest.mark.parametrize("kite", [0, 1])
def test_nautilus_export_creases_reach_cut_edges(spacing, scale, kite, tmp_path):
    recipe = Path(__file__).resolve().parents[1] / "patterns/elecia_shells/nautilus_halfshell.toml"
    config = load_config(recipe)
    config["pattern"]["elecia_shells"].update(
        spacing_multiplier=spacing, curve_scale=scale, kite_layers=kite)
    project = build_project(config)
    destination = tmp_path / "nautilus_simulator.svg"
    write_svg(project, destination)
    paths = ET.parse(destination).findall(f".//{{{SVG}}}path")
    boundary = next(p for p in paths if p.attrib["stroke"] == "#000000")
    # Inspect serialized endpoints, including SVG rounding and its inverted y axis.
    def points(path):
        return np.array([float(v) for v in path.attrib["d"].split()
                         if v not in ("M", "L", "C")]).reshape(-1, 2)

    polygon = points(boundary)
    for path in paths:
        if path is boundary:
            continue
        for point in points(path)[[0, -1]]:
            distances = []
            for a, b in zip(polygon, polygon[1:]):
                delta = b-a
                t = np.clip((point-a) @ delta / (delta @ delta), 0, 1)
                distances.append(np.linalg.norm(point-(a+t*delta)))
            assert min(distances) < 2e-8, (path.attrib["id"], point, min(distances))


@pytest.mark.parametrize(
    "settings",
    [
        {"model": "typo"},
        {"layers": True},
        {"layers": 1001},
        {"central_left_degrees": 0, "central_right_degrees": 0},
        {"spirality_left_degrees": 90},
        {"curve_scale": 0},
        {"spacing_multiplier": -0.1},
        {"spacing_multiplier": True},
        {"spacing_multiplier": float("nan")},
        {"spacing_multiplier": float("inf")},
        {"angle_growth": -1},
        {"kite_layers": 1.5},
        {"cut_tip": "false"},
        {"half_shell": "true"},
        {"half_shell": True},  # Default spirality angles are asymmetric.
        {"half_shell": True, "central_left_degrees": 20,
         "spirality_left_degrees": 15},
        {"model": "conch", "half_shell": True},
        {"cross_color": "orange"},
        {"model": "conch", "kite_layers": 1},
        {"model": "conch", "bottom_extension": -1},
        {"model": "conch", "bottom_color": "magenta"},
        {"model": "lommel"},
        {"model": "curlpool", "rotation_degrees": 0, "cut_tip": False},
        {"model": "curlpool", "curve_bulge": 2},
        {"model": "curlpool", "layers": 1, "bottom_extension": 1},
        {"model": "alicorn", "polygon_sides": 4},
        {"model": "alicorn", "bottom_extension": 1},
        {"model": "alicorn", "row_colors": []},
        {"model": "alicorn", "row_colors": "red"},
        {"model": "alicorn", "row_colors": ["orange"]},
        {"model": "alicorn", "row_colors": [["red"]]},
        {
            "model": "alicorn",
            "row_color": "red",
            "row_colors": ["red", "blue"],
        },
    ],
)
def test_invalid_shell_settings(settings):
    with pytest.raises(ValueError):
        build_project({"pattern": {"elecia_shells": settings}})


@pytest.mark.parametrize(
    "extra",
    [
        {"kernel": {}},
        {"pattern": {"elecia_shells": {}, "lines": ["A"]}},
    ],
)
def test_shells_cannot_mix_with_other_generators(extra):
    config = {"pattern": {"elecia_shells": {}}}
    config.update(extra)
    with pytest.raises(ValueError):
        build_project(config)


@pytest.mark.parametrize(
    "colors,expected",
    [
        ({}, ["red"] * 5),
        ({"row_color": "blue"}, ["blue"] * 5),
        (
            {"row_colors": ["red", "blue"]},
            ["red", "blue", "red", "blue", "red"],
        ),
        (
            {"row_colors": ["blue", "red", "red"]},
            ["blue", "red", "red", "blue", "red"],
        ),
    ],
)
def test_alicorn_row_colors_preserve_curves_and_closures(colors, expected):
    settings = {"model": "alicorn", "layers": 5, "closed_rows": True}
    baseline, outline, _ = elecia_shells(settings)
    strokes, colored_outline, _ = elecia_shells({**settings, **colors})
    assert [stroke.color for stroke in strokes] == expected
    assert len(colored_outline.segments) == len(outline.segments)
    for actual, reference in zip(colored_outline.segments, outline.segments):
        np.testing.assert_array_equal(actual.points, reference.points)
    for actual, reference in zip(strokes, baseline):
        assert len(actual.segments) == 2
        for segment, unchanged in zip(actual.segments, reference.segments):
            np.testing.assert_array_equal(segment.points, unchanged.points)


def test_alicorn_alternating_colors_export_with_black_outline(tmp_path):
    project = build_project(
        {
            "pattern": {
                "elecia_shells": {
                    "model": "alicorn",
                    "layers": 6,
                    "row_colors": ["red", "blue"],
                }
            },
            "boundary": {"shape": "pattern"},
        }
    )
    for target in ("simulator", "cricut"):
        dest = tmp_path / f"{target}.svg"
        write_svg(project, dest, target)
        paths = ET.parse(dest).findall(f".//{{{SVG}}}path")
        paths.sort(key=lambda p: int(p.attrib["id"].rsplit("-", 1)[1]))
        assert [p.attrib["stroke"] for p in paths] == (
            ["#ff0000", "#0000ff"] * 3 + ["#000000"]
        )
        assert paths[-1].attrib["d"].count("C ") == 1


@pytest.mark.parametrize(
    "rho,sigma,cut_tip", [(10, 20, False), (20, 10, False), (0, 20, True)]
)
def test_alicorn_broad_cut_continues_row_progression(rho, sigma, cut_tip):
    settings = {
        "model": "alicorn",
        "rotation_degrees": rho,
        "spirality_degrees": sigma,
        "cut_tip": cut_tip,
        "layers": 2,
    }
    strokes, boundary, _ = elecia_shells(settings)
    assert isinstance(boundary, Stroke)
    curve = next(s for s in boundary.segments if len(s.points) == 4)
    first = strokes[0].segments[0].points
    second = strokes[1].segments[0].points
    # Fit the forward similarity from two observed rows independently.
    z0 = first[:, 0] + 1j * first[:, 1]
    z1 = second[:, 0] + 1j * second[:, 1]
    ratio = (z1[-1] - z1[0]) / (z0[-1] - z0[0])
    offset = z1[0] - ratio * z0[0]
    previous = curve.points[::-1, 0] + 1j * curve.points[::-1, 1]
    np.testing.assert_allclose(previous * ratio + offset, z0, atol=1e-12)
    assert np.linalg.norm(curve.end - first[0]) > 0
    for left, right in zip(
        boundary.segments, boundary.segments[1:] + boundary.segments[:1]
    ):
        np.testing.assert_array_equal(left.end, right.start)
    _, single, _ = elecia_shells({**settings, "layers": 1})
    single_curve = next(s for s in single.segments if len(s.points) == 4)
    np.testing.assert_array_equal(single_curve.points, curve.points)


def test_curved_boundary_clipping_polygon_respects_tolerance():
    curve = Segment(np.array([[0, 0], [0, 3], [3, 3], [3, 0]]))
    boundary = Stroke([curve, Segment(np.array([[3, 0], [0, 0]]))])
    tolerance = 0.001
    polygon = boundary_polygon(boundary, tolerance)
    a, b = polygon[:-1], polygon[1:]
    delta = b - a
    squared_lengths = np.sum(delta * delta, axis=1)
    for t in np.linspace(0, 1, 501):
        point = curve.at(t)
        projection = np.sum((point - a) * delta, axis=1) / squared_lengths
        u = np.clip(projection, 0, 1)
        distance = np.linalg.norm(a + u[:, None] * delta - point, axis=1)
        assert np.min(distance) <= tolerance


@pytest.mark.parametrize("pleats", [1, 2, 7])
def test_conch_bottom_has_fixed_red_sides_and_blue_bisectors(pleats, tmp_path):
    settings = {
        "model": "conch",
        "bottom_pleats": pleats,
        "cross_color": "blue",
        "diagonal_color": "red",
    }
    strokes, _, _ = elecia_shells(settings)
    bottom = [s for s in strokes if s.label == "conch bottom"]
    sides = [s.segments[0] for s in bottom if s.color == "red"]
    bisectors = [s.segments[0] for s in bottom if s.color == "blue"]
    assert len(sides) == pleats + 1
    assert len(bisectors) == (pleats + 1) // 2
    for bisector in bisectors:
        ends = []
        for side in sides:
            if np.allclose(side.start, bisector.start):
                ends.append(side.end)
            elif np.allclose(side.end, bisector.start):
                ends.append(side.start)
        assert len(ends) == 2
        midpoint = np.mean(ends, axis=0)
        np.testing.assert_allclose(bisector.end, midpoint, atol=1e-12)
        lengths = [np.linalg.norm(end - bisector.start) for end in ends]
        np.testing.assert_allclose(lengths[0], lengths[1])
    project = build_project(
        {
            "pattern": {"elecia_shells": settings},
            "boundary": {"shape": "pattern"},
        }
    )
    assignments = {"red": "#ff0000", "blue": "#0000ff"}
    for target in ("simulator", "cricut"):
        dest = tmp_path / f"{target}.svg"
        write_svg(project, dest, target)
        paths = ET.parse(dest).findall(f".//{{{SVG}}}path")
        colors = {}
        for path in paths:
            index = int(path.attrib["id"].rsplit("-", 1)[1])
            colors[index] = path.attrib["stroke"]
        for i, stroke in enumerate(project.strokes, 1):
            if stroke.label == "conch bottom":
                assert colors[i] == assignments[stroke.color]
        assert "#ff00ff" not in colors.values()
        assert "#000000" in colors.values()


def test_previously_broken_options_and_alternative_boundaries():
    for settings in (
        {"model": "curlpool", "cut_tip": True, "curve_bulge": 0},
        {"model": "conch", "cut_tip": False},
        {"model": "turbinator", "curve_scale": 1, "kite_layers": 1},
        {"model": "alicorn", "closed_rows": True},
    ):
        project = build_project(
            {
                "pattern": {"elecia_shells": settings},
                "boundary": {"shape": "pattern"},
            }
        )
        assert project.strokes
    for boundary in ({"enabled": False}, {"width": "4in", "height": "4in"}):
        project = build_project(
            {"pattern": {"elecia_shells": {}}, "boundary": boundary}
        )
        assert project.strokes
