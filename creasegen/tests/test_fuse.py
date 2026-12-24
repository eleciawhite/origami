"""Independent reference geometry and shaped-boundary regression checks."""

import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from creasegen_core import build_project, load_config
from creasegen_core.export import SVG, path_data, write_svg
from creasegen_core.generators.fuse import whirlpool
from creasegen_core.generators.elecia_shells import elecia_shells
from creasegen_core.geometry import Segment
from creasegen_core.polygon import clip_polygon, contains
from creasegen_core.validation import COLORS

BASE = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
CASES = json.loads((FIXTURES / "fuse_reference.json").read_text())["cases"]


@pytest.mark.parametrize("name", CASES)
def test_fuse_matches_reference_geometry(name, assert_contains_curve):
    case = CASES[name]
    config = load_config(BASE / f"patterns/fuse_spirals/{name}.toml")
    kind = case["generator"]
    if kind == "ammonite":
        settings = config["pattern"]["elecia_shells"]
        assert settings["model"] == "turbinator"
        settings.update(centerline=False, tip_crease=False)
        strokes, outline, _ = elecia_shells(settings)
        # Reorient about the short tip and split the continuous cross crease
        # to compare against the independent original four-stroke rows.
        tip = outline[1].copy()
        outline = (outline - tip)[:, ::-1]
        rows = []
        for i in range(0, len(strokes), 3):
            cross, left, right = strokes[i:i+3]
            a = right.segments[0].start
            for points, color in (
                ([a, cross.segments[0].end], cross.color),
                ([a, cross.segments[0].start], cross.color),
                (right.segments[0].points, right.color),
                (left.segments[0].points, left.color),
            ):
                rows.append((Segment((np.array(points) - tip)[:, ::-1]), color))
    else:
        strokes, outline, _ = whirlpool(config["pattern"][kind])
    with np.load(FIXTURES / "fuse_reference.npz") as reference:
        if kind == "ammonite":
            # Recipes use the default unit width; compare at the archived scale.
            factor = np.ptp(reference[name + "_outline"][:3, 1]) / np.ptp(outline[:3, 1])
            outline *= factor
            rows = [(Segment(segment.points * factor), color) for segment, color in rows]
        np.testing.assert_allclose(
            outline,
            reference[name + "_outline"],
            atol=1e-11,
        )
        if kind == "whirlpool":
            triangles = reference[name + "_triangles"]
            assert len(strokes) == len(triangles) * 3
            for i, triangle in enumerate(triangles):
                for j in range(3):
                    end = j + 2
                    np.testing.assert_allclose(
                        strokes[3 * i + j].segments[0].points,
                        triangle[j:end],
                        atol=1e-11,
                    )
        else:
            assert len(rows) == len(case["colors"])
            for i, (segment, color) in enumerate(rows):
                old = reference[f"{name}_{i:03}"]
                expected = {"r": "red", "b": "blue"}
                assert color == expected[case["colors"][i]]
                if settings.get("spacing_multiplier", 1) != 1:
                    # The archived straight crease is retained inside its boundary extension.
                    segment = assert_contains_curve(segment, Segment([old[0], old[-1]]))
                # Reference points follow a quadratic with handle=start.
                new = [segment.at(t**2) for t in np.linspace(0, 1, len(old))]
                np.testing.assert_allclose(new, old, atol=1e-11)


@pytest.mark.parametrize("name", CASES)
def test_native_outline_is_closed_and_score_paths_are_inside(name, tmp_path):
    config = load_config(BASE / f"patterns/fuse_spirals/{name}.toml")
    project = build_project(config)
    boundary = [s for s in project.strokes if s.label == "paper boundary"]
    assert len(boundary) == 1
    segments = boundary[0].segments
    polygon = np.array([s.start for s in segments] + [segments[-1].end])
    np.testing.assert_array_equal(polygon[0], polygon[-1])
    np.testing.assert_allclose(project.page[0], polygon.min(axis=0))
    np.testing.assert_allclose(project.page[1], polygon.max(axis=0))
    assert not project.warnings
    assert (project.page[1] - project.page[0]).max() == pytest.approx(304.8)
    for stroke in project.strokes:
        if stroke.label == "paper boundary":
            continue
        for segment in stroke.segments:
            for t in np.linspace(0, 1, 9):
                assert contains(segment.at(t), polygon)
            # No score is also a boundary cut.
            assert contains(segment.at(0.5), polygon, include_boundary=False)
    for target in ("simulator", "cricut"):
        dest = tmp_path / f"{target}.svg"
        write_svg(project, dest, target)
        root = ET.parse(dest).getroot()
        paths = root.findall(f".//{{{SVG}}}path")
        colors = {p.attrib["stroke"] for p in paths}
        assert colors == {"#ff0000", "#0000ff", "#000000"}
        assert len([p for p in paths if p.attrib["stroke"] == "#000000"]) == 1


@pytest.mark.parametrize("spacing", [0.75, 1, 2])
@pytest.mark.parametrize("layers", [1, 5])
def test_ammonite_centerline_connects_tip_angles_and_far_edge(spacing, layers):
    settings = load_config(BASE / "patterns/fuse_spirals/ammonite_ca30_sa15.toml")["pattern"]["elecia_shells"]
    settings.update(spacing_multiplier=spacing, layers=layers)
    original, outline, _ = elecia_shells(settings)
    strokes, new_outline, _ = elecia_shells({**settings, "centerline": True})
    np.testing.assert_array_equal(new_outline, outline)
    assert len(strokes) == len(original) + 1
    for before, after in zip(original, strokes):
        assert before.color == after.color
        np.testing.assert_array_equal(
            before.segments[0].points, after.segments[0].points
        )
    center = strokes[-1]
    assert center.color == "red"
    assert len(center.segments) == 1
    segment = center.segments[0]
    np.testing.assert_array_equal(segment.start, outline[1])
    np.testing.assert_allclose(segment.end, (outline[-3] + outline[-2]) / 2)
    height = segment.end[1] - segment.start[1]
    for stroke in original[1::3]:
        a = stroke.segments[0].start
        t = (a[1] - segment.start[1]) / height
        assert 0 < t < 1
        np.testing.assert_allclose(segment.at(t), a, atol=1e-12)


@pytest.mark.parametrize("target", ["cricut", "simulator"])
@pytest.mark.parametrize("cross_color", [None, "red", "magenta"])
def test_ammonite_centerline_uses_cross_color(target, cross_color, tmp_path):
    config = load_config(
        BASE / "patterns/fuse_spirals/ammonite_ca30_sa10.toml",
    )
    settings = config["pattern"]["elecia_shells"]
    settings.update(centerline=True, diagonal_color="blue")
    settings.pop("cross_color", None)
    if cross_color is not None:
        settings["cross_color"] = cross_color
    expected = cross_color or "red"
    project = build_project(config)
    centers = [s for s in project.strokes if s.label == "shell centerline"]
    assert len(centers) == 1
    assert len(centers[0].segments) == 1
    assert centers[0].color == expected
    dest = tmp_path / f"{target}.svg"
    write_svg(project, dest, target)
    paths = ET.parse(dest).getroot().findall(f".//{{{SVG}}}path")
    data = path_data(project, centers[0].segments)
    center_paths = [p for p in paths if p.attrib["d"] == data]
    assert len(center_paths) == 1
    assert center_paths[0].attrib["stroke"] == COLORS[expected]
    assert len([p for p in paths if p.attrib["stroke"] == "#000000"]) == 1


@pytest.mark.parametrize("value", ["true", 1, 0, None])
def test_ammonite_centerline_requires_boolean(value):
    with pytest.raises(ValueError, match="centerline must be true or false"):
        elecia_shells({"centerline": value})


@pytest.mark.parametrize("spacing", [0.75, 1, 2])
@pytest.mark.parametrize("curve_scale", [1, 0.95])
def test_ammonite_spacing_preserves_triangles_and_multiplies_advance(
    spacing, curve_scale, assert_contains_curve,
):
    settings = load_config(BASE / "patterns/fuse_spirals/ammonite_ca30_sa15.toml")["pattern"]["elecia_shells"]
    settings["curve_scale"] = curve_scale
    baseline, outline, _ = elecia_shells(settings)
    spaced, new_outline, _ = elecia_shells({**settings, "spacing_multiplier": spacing})
    np.testing.assert_array_equal(new_outline[:3], outline[:3])
    per_row = 3 if curve_scale == 1 else 4
    for i in range(0, len(baseline), per_row):
        a = baseline[i+per_row-1].segments[0].start
        offset = [0, (spacing - 1) * (a[1] - outline[1, 1])]
        for old, new in zip(baseline[i:i+per_row], spaced[i:i+per_row]):
            assert_contains_curve(new.segments[0], old.segments[0].transformed(offset=offset))
            assert new.color == old.color


@pytest.mark.parametrize("cut_tip", [False, True])
@pytest.mark.parametrize("half_shell", [False, True])
def test_centerline_replaces_tip_slit_and_never_duplicates_center_cut(cut_tip, half_shell):
    strokes, boundary, _ = elecia_shells({
        "spirality_left_degrees": 15, "spirality_right_degrees": 15,
        "layers": 3, "centerline": True, "cut_tip": cut_tip,
        "half_shell": half_shell, "spacing_multiplier": 1.5,
    })
    assert not any(s.label == "tip" for s in strokes)
    centers = [s for s in strokes if s.label == "shell centerline"]
    assert len(centers) == (0 if half_shell else 1)
    if centers:
        start = boundary[:2].mean(axis=0) if cut_tip else boundary[1]
        np.testing.assert_allclose(centers[0].segments[0].start, start)
        np.testing.assert_allclose(centers[0].segments[0].end, boundary[-3:-1].mean(axis=0))


def test_polygon_clips_concave_outline_and_removes_boundary_only_pieces():
    polygon = np.array(
        [
            [0, 0],
            [4, 0],
            [4, 4],
            [3, 4],
            [3, 1],
            [1, 1],
            [1, 4],
            [0, 4],
            [0, 0],
        ],
        dtype=float,
    )
    pieces = clip_polygon(Segment([[-1, 2], [5, 2]]), polygon)
    np.testing.assert_allclose(
        [p.points for p in pieces],
        [[[0, 2], [1, 2]], [[3, 2], [4, 2]]],
        atol=1e-11,
    )
    edge = Segment([[-1, 1], [5, 1]])
    pieces = clip_polygon(edge, polygon, include_boundary=False)
    np.testing.assert_allclose(
        [p.points for p in pieces],
        [[[0, 1], [1, 1]], [[3, 1], [4, 1]]],
        atol=1e-11,
    )


def test_polygon_clipping_preserves_exact_cubic_geometry():
    # x=3*t, y=3*t*(1-t); boundaries cross at t=1/3 and 2/3.
    curve = Segment([[0, 0], [1, 1], [2, 1], [3, 0]])
    polygon = np.array([[1, -1], [2, -1], [2, 2], [1, 2], [1, -1]])
    pieces = clip_polygon(curve, polygon)
    assert len(pieces) == 1
    assert len(pieces[0].points) == 4
    for t in np.linspace(0, 1, 25):
        np.testing.assert_allclose(
            pieces[0].at(t),
            curve.at((1 + t) / 3),
            atol=1e-11,
        )


@pytest.mark.parametrize(
    "kind,settings",
    [
        ("elecia_shells", {"central_left_degrees": 0, "central_right_degrees": 0}),
        ("elecia_shells", {"spirality_left_degrees": 85}),
        ("elecia_shells", {"spacing_multiplier": 0}),
        ("elecia_shells", {"layers": True}),
        ("elecia_shells", {"initial_width": float("nan")}),
        ("elecia_shells", {"tip_height": 0}),
        ("elecia_shells", {"tip_height": float("nan")}),
        ("elecia_shells", {"tip_height": "auto", "spirality_degrees": 0}),
        ("elecia_shells", {"tip_height": "auto", "spirality_right_degrees": 90}),
        ("elecia_shells", {"tip_crease": "false"}),
        ("elecia_shells", {"centerline": True, "spirality_left_degrees": 10}),
        ("whirlpool", {"polygon_sides": 2}),
        ("whirlpool", {"spirality_degrees": 150}),
        ("whirlpool", {"angle_offsets_degrees": [0, 10]}),
        ("whirlpool", {"cross_color": "orange"}),
        ("whirlpool", {"glue_tab": True}),
    ],
)
def test_invalid_fuse_settings_fail_clearly(kind, settings):
    with pytest.raises(ValueError):
        build_project({"pattern": {kind: settings}})


@pytest.mark.parametrize(
    "config",
    [
        {"pattern": {"whirlpool": {}, "elecia_shells": {}}},
        {"pattern": {"elecia_shells": {}, "lines": ["A"]}},
        {"pattern": {"whirlpool": {}}, "kernel": {}},
        {"pattern": {"lines": ["A"]}, "boundary": {"shape": "pattern"}},
        {"pattern": {"elecia_shells": {}}, "boundary": {"shape": "triangle"}},
        {
            "pattern": {"elecia_shells": {}},
            "boundary": {"shape": "pattern", "margin": 1},
        },
        {
            "pattern": {"elecia_shells": {}},
            "boundary": {"shape": "pattern", "enabled": False},
        },
    ],
)
def test_incompatible_generator_or_boundary_settings(config):
    with pytest.raises(ValueError):
        build_project(config)


def test_specialized_ammonite_entry_point_is_removed():
    with pytest.raises(ValueError, match="unknown setting.*ammonite"):
        build_project({"pattern": {"ammonite": {}}})


def test_fuse_rectangle_and_disabled_boundaries_still_work():
    project = build_project(
        {
            "pattern": {"elecia_shells": {}},
            "boundary": {"width": "4in", "height": "4in"},
        }
    )
    assert len(project.strokes[-1].segments) == 4
    np.testing.assert_allclose(project.page[1] - project.page[0], 101.6)
    project = build_project(
        {"pattern": {"elecia_shells": {}}, "boundary": {"enabled": False}}
    )
    assert not any(s.color == "black" for s in project.strokes)


def test_whirlpool_custom_offsets_and_assignments():
    default, outline, _ = whirlpool({})
    same, same_outline, _ = whirlpool(
        {
            "angle_offsets_degrees": [0, 20, 40, 60],
            "cross_color": "blue",
            "diagonal_color": "red",
        }
    )
    np.testing.assert_allclose(outline, same_outline)
    # AC and BC meet at the near-right-angle corner; AB is the diagonal.
    for i in range(0, len(default), 3):
        end = i + 3
        assert [s.color for s in default[i:end]] == ["blue", "red", "red"]
        assert [s.color for s in same[i:end]] == ["red", "blue", "blue"]
    for old, new in zip(default, same):
        np.testing.assert_allclose(
            old.segments[0].points,
            new.segments[0].points,
        )
        assert old.color != new.color
