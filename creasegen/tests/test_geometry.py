import numpy as np
import pytest

from creasegen_core.geometry import Segment, Stroke, clip_segment, deduplicate, rotation
from creasegen_core.generators.kernels import Kernel
from creasegen_core.generators.katetess import expand_pattern, interpret_line, interpret_tess


@pytest.mark.parametrize('kind,shape', [('agnesi', 10), ('agnesi', 180), ('agnesi', 270),
                                         ('gaussian', .1), ('gaussian', .5), ('gaussian', 2)])
def test_physical_kernel_error_after_stretch_and_rotation(kind, shape):
    k = Kernel(kind=kind, angle_degrees=shape if kind == 'agnesi' else 180,
               sigma=shape if kind == 'gaussian' else .5, width=.99, height=.4)
    scale, vertical_stretch, tolerance = 609.6, 3., .05
    pieces = k.half(tolerance/(scale*vertical_stretch))
    transform = rotation(37) @ np.diag([scale*.7, scale*vertical_stretch])
    for piece in pieces:
        for u in np.linspace(0, 1, 41):
            point = piece.at(u)
            t = point[0] / (k.width/2)
            actual = np.array([point[0], k.evaluate(t)[0]])
            assert np.linalg.norm(transform @ (point-actual)) <= tolerance
    np.testing.assert_allclose(pieces[0].start, [0, 0], atol=1e-12)
    np.testing.assert_allclose(pieces[-1].end, [.495, .4], atol=1e-12)


def test_cubic_clipping_splits_multiple_crossings_without_flattening():
    s = Segment([[-2, 0], [4, 3], [-4, -3], [2, 0]])
    box = np.array([[-.2, -2], [.2, 2]])
    pieces = clip_segment(s, box)
    assert len(pieces) >= 3
    for part in pieces:
        assert len(part.points) == 4
        points = np.array([part.at(t) for t in np.linspace(0, 1, 100)])
        assert np.all(points >= box[0]-1e-8)
        assert np.all(points <= box[1]+1e-8)
    assert any(np.linalg.norm(a.end-b.start) > .1 for a, b in zip(pieces, pieces[1:]))


def test_split_is_exact_and_bounds_use_extrema():
    s = Segment([[0, 0], [1, 3], [2, 3], [3, 0]])
    a, b = s.split(.37)
    for t in np.linspace(0, 1, 31):
        np.testing.assert_allclose(a.at(t), s.at(.37*t), atol=1e-12)
        np.testing.assert_allclose(b.at(t), s.at(.37+.63*t), atol=1e-12)
    np.testing.assert_allclose(s.bounds(), [[0, 0], [3, 2.25]])


def test_phase_is_geometric_and_moves_gaps():
    k = Kernel()
    stroke, _, cursor = interpret_line('red - x - o1', k, 1e-4)
    assert cursor[0] == 3
    intervals = sorted((round(s.start[0], 8), round(s.end[0], 8)) for s in stroke.segments)
    assert intervals == [(0, .5), (1.5, 2.5), (2.5, 3)]
    with pytest.raises(ValueError, match='before rotation'):
        interpret_line('red A r30 o1', k, 1e-4)


def test_radial_operation_can_rotate_a_phased_motif():
    k = Kernel()
    phased, _, _ = interpret_line('red A o1', k, 1e-4)
    rotated, _, _ = interpret_line('red A o1 r37', k, 1e-4)
    for a, b in zip(phased.segments, rotated.segments):
        np.testing.assert_allclose(a.points @ rotation(37).T, b.points, atol=1e-12)
    lines = expand_pattern({'operations': [{'kind': 'radial', 'motif': 'A o1', 'repeats': 5}]}, k, 1e-4)
    assert len(interpret_tess('phased radial', lines, k)) == 5


def test_automatic_radial_center_closes_without_extra_copy():
    k = Kernel()
    lines = expand_pattern({'operations': [{'kind': 'radial', 'repeats': 7, 'motif': 'A'}]}, k, 1e-4)
    assert len(lines) == 7
    strokes = interpret_tess('radial', lines, k)
    for previous, following in zip(strokes, strokes[1:]+strokes[:1]):
        np.testing.assert_allclose(previous.segments[-1].end, following.segments[0].start, atol=1e-9)


def test_cumulative_rotation_moves_previous_geometry():
    k = Kernel()
    stroke, _, cursor = interpret_line('red - r90 x0 - r90', k, 1e-4)
    np.testing.assert_allclose(stroke.segments[0].end, [-1, 0], atol=1e-12)
    np.testing.assert_allclose(stroke.segments[-1].end, [0, 1], atol=1e-12)


def test_reverse_duplicate_removed_but_conflicting_assignment_reported():
    s = Segment([[0, 0], [1, 0]])
    rows = [Stroke([s], 'red'), Stroke([Segment(s.points[::-1])], 'red'), Stroke([s], 'blue')]
    kept, removed, conflicts = deduplicate(rows)
    assert removed == conflicts == 1
    assert len(kept) == 2


def test_custom_bezier_is_exact_and_has_expected_symbol_endpoints():
    k = Kernel(kind='bezier', control_points=[[0, 0], [.2, 0], [.8, 1], [1, 1]])
    assert len(k.half(1e-12)) == 1
    for symbol, ends in {'A': (0, 0), 'a': (-.4, -.4), 'B': (-.4, .4),
                         'b': (.4, -.4), 'C': (-.4, .4), 'c': (.4, -.4),
                         'U': (0, 0), 'u': (.4, .4)}.items():
        pieces = k.motif(symbol, 1e-4)
        np.testing.assert_allclose(pieces[0].start, [0, ends[0]])
        np.testing.assert_allclose(pieces[-1].end, [1, ends[1]])
