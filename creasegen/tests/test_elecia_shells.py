"""Independent legacy geometry and exact curved shell export checks."""

from collections import defaultdict
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from creasegen_core import build_project
from creasegen_core.export import SVG, write_svg
from creasegen_core.generators.elecia_shells import elecia_shells
from creasegen_core.generators.elecia_shells.common import quadratic
from creasegen_core.geometry import Segment
from creasegen_core.polygon import contains

FIXTURES = Path(__file__).parent / "fixtures"
REFERENCE = json.loads((FIXTURES / "elecia_shells_legacy.json").read_text())
CASES = REFERENCE["cases"]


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


@pytest.mark.parametrize("name", CASES)
def test_shell_geometry_matches_independent_original_functions(name):
    strokes, outline, _ = elecia_shells(CASES[name]["settings"])
    new = [s for stroke in strokes for s in stroke.segments]
    with np.load(FIXTURES / "elecia_shells_legacy.npz") as reference:
        old_outline = reference[name + "_outline"]
        if not np.array_equal(old_outline[0], old_outline[-1]):
            old_outline = np.vstack([old_outline, old_outline[0]])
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
    polygon = np.array(
        [s.start for s in boundary.segments] + [boundary.segments[-1].end]
    )
    np.testing.assert_allclose(polygon[0], polygon[-1])
    for stroke in project.strokes:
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


@pytest.mark.parametrize(
    "settings",
    [
        {"model": "typo"},
        {"layers": True},
        {"layers": 1001},
        {"central_left_degrees": 0, "central_right_degrees": 0},
        {"spirality_left_degrees": 90},
        {"curve_scale": 0},
        {"angle_growth": -1},
        {"kite_layers": 1.5},
        {"cut_tip": "false"},
        {"cross_color": "orange"},
        {"model": "conch", "kite_layers": 1},
        {"model": "conch", "bottom_extension": -1},
        {"model": "lommel", "growth_ratio": 0},
        {"model": "lommel", "cross_curve": "unknown"},
        {"model": "lommel", "doubled": "false"},
        {"model": "curlpool", "rotation_degrees": 0, "cut_tip": False},
        {"model": "curlpool", "curve_bulge": 2},
        {"model": "curlpool", "layers": 1, "bottom_extension": 1},
        {"model": "alicorn", "polygon_sides": 4},
        {"model": "alicorn", "bottom_extension": 1},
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
