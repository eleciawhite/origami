from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from creasegen_core import build_project, load_config
from creasegen_core.export import SVG, write_svg
from creasegen_core.generators.kernels import Kernel
from creasegen_core.generators.katetess import interpret_tess

BASE = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('config_path', sorted((BASE/'patterns').rglob('*.toml')), ids=lambda p: p.stem)
def test_all_examples_export_real_cubics_with_supported_attributes(config_path, tmp_path):
    config = load_config(config_path)
    project = build_project(config)
    straight = config_path.parent.name in ('lang_tiling', 'fuse_spirals')
    if 'yoshimura_sines' in config.get('pattern', {}):
        sine = config['pattern']['yoshimura_sines']
        straight = sine.get('amplitude', .25) == 0 or sine.get('frequency', 1) == 0
    if 'elecia_shells' in config.get('pattern', {}):
        shell = config['pattern']['elecia_shells']
        model = shell.get('model', 'turbinator')
        straight = (
            (
                model in ('turbinator', 'conch')
                and shell.get('curve_scale', .95) == 1
            )
            or (model == 'curlpool' and shell.get('curve_bulge', .2) == 0)
            or (
                model == 'lommel'
                and shell.get('cross_curve', 'mean') == 'straight'
                and shell.get('diagonal_curve', 'mean') == 'straight'
            )
        )
    for target in ('simulator', 'cricut'):
        dest = tmp_path/f'{target}.svg'
        write_svg(project, dest, target)
        tree = ET.parse(dest)
        assert tree.getroot().attrib['width'].endswith('mm')
        paths = tree.findall(f'.//{{{SVG}}}path')
        assert any('C ' in p.attrib['d'] for p in paths) is not straight
        for p in paths:
            assert p.attrib['fill'] == 'none'
            assert p.attrib['stroke'] in ['#ff0000', '#0000ff', '#000000', '#00ff00', '#ffff00', '#ff00ff']
            assert 'transform' not in p.attrib
            assert 'nan' not in p.attrib['d'].lower()
            assert set(re.findall('[A-Za-z]', p.attrib['d'])) <= {'M', 'L', 'C'}
        assert not tree.findall(f'.//{{{SVG}}}clipPath')
        if target == 'simulator':
            assert not tree.findall(f'.//{{{SVG}}}g')
    for stroke in project.strokes:
        for segment in stroke.segments:
            box = segment.bounds()
            assert np.all(box[0] >= project.page[0]-1e-7)
            assert np.all(box[1] <= project.page[1]+1e-7)


def test_sizing_is_uniform_and_boundary_clips_actual_geometry():
    cfg = {'pattern': {'lines': ['red A U A U']}, 'output': {'width': '24in'},
           'boundary': {'width': '12in', 'height': '12in'}}
    p = build_project(cfg)
    np.testing.assert_allclose(p.page[1]-p.page[0], [304.8, 304.8])
    assert any('clipped' in warning for warning in p.warnings)
    for stroke in p.strokes:
        for s in stroke.segments:
            assert s.bounds()[0][0] >= -152.4-1e-8
            assert s.bounds()[1][0] <= 152.4+1e-8
    cfg['boundary'] = {'enabled': False}
    uncut = build_project(cfg)
    assert uncut.page[1][0]-uncut.page[0][0] == pytest.approx(609.6)
    assert all(s.color != 'black' for s in uncut.strokes)


def test_opacity_encoded_per_path_and_cricut_keeps_visible_score_paths(tmp_path):
    p = build_project({'pattern': {'lines': ['red A', 'blue U']}, 'output': {'fold_angle': 90}})
    for target, expected in [('simulator', .5), ('cricut', 1.)]:
        dest = tmp_path/f'{target}.svg'
        write_svg(p, dest, target)
        paths = ET.parse(dest).findall(f'.//{{{SVG}}}path')
        for path in paths:
            if path.attrib['stroke'] in ('#ff0000', '#0000ff'):
                assert float(path.attrib['stroke-opacity']) == expected
                assert path.attrib['opacity'] == '1'


@pytest.mark.parametrize('change', [
    {'kernel': {'type': 'typo'}}, {'kernel': {'width': 0}}, {'kernel': {'angle_degrees': float('nan')}},
    {'output': {'tolerence': '.1mm'}}, {'output': {'width': '-12in'}},
    {'boundary': {'enabled': 'false'}}, {'pattern': {'lines': ['red ABC']}},
    {'pattern': {'operations': [{'kind': 'rotate_snip', 'angle': 0}]}},
    {'pattern': {'operations': [{'kind': 'radial', 'repeats': 0}]}},
])
def test_invalid_configuration_is_rejected(change):
    config = {'pattern': {'lines': ['red A']}}
    config.update(change)
    with pytest.raises((ValueError, TypeError)):
        build_project(config)


def test_cli_paths_are_relative_to_config_and_check_does_not_write(tmp_path):
    config = tmp_path/'project.toml'
    config.write_text('name="cli_test"\n[pattern]\nlines=["red A U"]\n', encoding='utf-8')
    cmd = [sys.executable, str(BASE/'creasegen.py'), str(config)]
    checked = subprocess.run(cmd+['--check'], cwd=tmp_path.parent, capture_output=True, text=True)
    assert checked.returncode == 0, checked.stderr
    assert not (tmp_path/'output').exists()
    exported = subprocess.run(cmd, cwd=tmp_path.parent, capture_output=True, text=True)
    assert exported.returncode == 0, exported.stderr
    assert (tmp_path/'output/cli_test_simulator.svg').is_file()
    config.write_text('[output]\ntolerence="oops"\n', encoding='utf-8')
    failed = subprocess.run(cmd, capture_output=True, text=True)
    assert failed.returncode == 2
    assert 'unknown setting' in failed.stderr
    assert 'Traceback' not in failed.stderr


def test_pretty22_matches_notebook_reference_geometry():
    # Fixture comes from the original notebook, not the new implementation.
    # o's old gap/sample artifacts are intentionally cleaned up in four rows.
    cfg = load_config(BASE/'patterns/katetess/pretty22.toml')
    k = Kernel(width=.99, height=1, angle_degrees=270)
    rows = interpret_tess('pretty22', cfg['pattern']['lines'], k, tolerance=1e-5)
    fixture = np.load(Path(__file__).parent/'fixtures/pretty22_legacy.npz')
    phase_rows = {6, 8, 10, 12}
    for i, stroke in enumerate(rows):
        # Nearest distance to the original polyline, sampled along the new curves.
        samples = np.array([s.at(t) for s in stroke.segments for t in np.linspace(0, 1, 17)])
        old_raw = fixture[f'row_{i:02}']
        valid = np.isfinite(old_raw[:-1]).all(axis=1) & np.isfinite(old_raw[1:]).all(axis=1)
        a, b = old_raw[:-1][valid], old_raw[1:][valid]
        d = b-a
        denom = np.maximum(np.sum(d*d, axis=1), 1e-30)
        errors = []
        for point in samples:
            ts = np.clip(np.sum((point-a)*d, axis=1)/denom, 0, 1)
            errors.append(np.linalg.norm(a+ts[:, None]*d-point, axis=1).min())
        # Non-phase rows match the old analytic shape to its polyline accuracy.
        # Phase rows lose small missing-point artifacts, <= 5% of a motif width.
        assert max(errors) < (.05 if i in phase_rows else .0002), (i, max(errors))
