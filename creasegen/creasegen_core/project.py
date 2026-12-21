"""Configuration, physical scaling, and actual geometric clipping."""
from dataclasses import dataclass, replace
from pathlib import Path
import re
import tomllib

import numpy as np

from .geometry import Segment, Stroke, bounds, clip_segment, deduplicate
from .generators.kernels import Kernel
from .generators.katetess import expand_pattern, interpret_tess
from .validation import number, only_keys
from .generators.yoshi import yoshimura_sines
from .generators.fuse import ammonite, whirlpool
from .generators.elecia_shells import elecia_shells
from .polygon import boundary_polygon, clip_polygon


def length_mm(value, context='length', allow_zero=False):
    if isinstance(value, str):
        match = re.fullmatch(r'\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(mm|cm|in|inch|inches|")\s*', value)
        if not match:
            raise ValueError(f'{context}: use a length such as "12in" or "0.05mm"')
        value = float(match[1]) * {'mm': 1, 'cm': 10, 'in': 25.4, 'inch': 25.4, 'inches': 25.4, '"': 25.4}[match[2]]
    value = number(value, context)
    if value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f'{context} must be {"nonnegative" if allow_zero else "positive"}')
    return value


def load_config(path):
    with Path(path).open('rb') as source:
        return tomllib.load(source)


@dataclass
class Project:
    name: str
    strokes: list[Stroke]
    page: np.ndarray
    tolerance_mm: float
    stroke_width_mm: float
    scale_mm: float
    expanded_lines: list[str]
    warnings: list[str]
    removed_duplicates: int


def build_project(config):
    only_keys(config, {'name', 'kernel', 'pattern', 'output', 'boundary'}, 'configuration')
    name = config.get('name', 'pattern')
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', name):
        raise ValueError('name must be a filename-safe name using letters, numbers, underscores, dots, or hyphens')
    k = config.get('kernel', {})
    only_keys(k, {'type', 'width', 'height', 'angle_degrees', 'sigma', 'control_points'}, 'kernel')
    if k.get('type', 'agnesi') != 'gaussian' and 'sigma' in k:
        raise ValueError('kernel.sigma is only used by gaussian kernels')
    if k.get('type', 'agnesi') != 'agnesi' and 'angle_degrees' in k:
        raise ValueError('kernel.angle_degrees is only used by agnesi kernels')
    kernel = Kernel(kind=k.get('type', 'agnesi'), **{key: value for key, value in k.items() if key != 'type'})
    output = config.get('output', {})
    only_keys(output, {'width', 'height', 'tolerance', 'stroke_width', 'directory', 'target', 'fold_angle'}, 'output')
    boundary = config.get('boundary', {})
    only_keys(boundary, {'enabled', 'width', 'height', 'margin', 'shape'}, 'boundary')
    enabled = boundary.get('enabled', True)
    if not isinstance(enabled, bool):
        raise ValueError('boundary.enabled must be true or false')
    if not enabled and set(boundary) - {'enabled'}:
        raise ValueError('Boundary dimensions/margin cannot be used with boundary.enabled=false')
    boundary_shape = boundary.get('shape', 'rectangle')
    if boundary_shape not in ('rectangle', 'pattern'):
        raise ValueError('boundary.shape must be rectangle or pattern')
    if boundary_shape == 'pattern' and set(boundary) & {'width', 'height', 'margin'}:
        raise ValueError('Pattern outlines use output sizing, not boundary width/height/margin')
    target = output.get('target', 'both')
    if target not in ('both', 'simulator', 'cricut'):
        raise ValueError('output.target must be both, simulator, or cricut')
    if 'directory' in output and (not isinstance(output['directory'], str) or not output['directory'].strip()):
        raise ValueError('output.directory must be a nonempty path string')
    tolerance = length_mm(output.get('tolerance', '0.05mm'), 'output.tolerance')
    stroke_width = length_mm(output.get('stroke_width', '0.2mm'), 'output.stroke_width')
    angle = number(output.get('fold_angle', 180), 'output.fold_angle')
    if not 0 <= angle <= 180:
        raise ValueError('output.fold_angle must be between 0 and 180 degrees')
    max_width = length_mm(output['width'], 'output.width') if 'width' in output else None
    max_height = length_mm(output['height'], 'output.height') if 'height' in output else None
    if max_width is None and max_height is None:
        max_width = max_height = 304.8

    pattern = config.get('pattern', {})
    generator_names = {
        'yoshimura_sines', 'ammonite', 'whirlpool', 'elecia_shells',
    }
    only_keys(pattern, {'lines', 'operations'} | generator_names, 'pattern')
    generators = set(pattern) & generator_names
    if generators:
        if len(generators) != 1 or len(pattern) != 1:
            raise ValueError('A generator cannot be mixed with another generator or lines/operations')
        if 'kernel' in config:
            raise ValueError('This generator does not use a kernel table')
    outline_generators = {'ammonite', 'whirlpool', 'elecia_shells'}
    if boundary_shape == 'pattern' and not generators & outline_generators:
        raise ValueError(
            'boundary.shape=pattern requires an ammonite, whirlpool '
            'or elecia_shells'
        )

    def geometry(local_tolerance):
        outline = None
        if 'yoshimura_sines' in pattern:
            strokes, lines = yoshimura_sines(pattern['yoshimura_sines'], local_tolerance)
        elif 'ammonite' in pattern:
            strokes, outline, lines = ammonite(pattern['ammonite'])
        elif 'whirlpool' in pattern:
            strokes, outline, lines = whirlpool(pattern['whirlpool'])
        elif 'elecia_shells' in pattern:
            strokes, outline, lines = elecia_shells(pattern['elecia_shells'])
        else:
            lines = expand_pattern(pattern, kernel, local_tolerance)
            strokes = interpret_tess(name, lines, kernel, local_tolerance)
        sizing_strokes = strokes
        if boundary_shape == 'pattern':
            if not isinstance(outline, Stroke):
                outline = Stroke(
                    [Segment([a, b]) for a, b in zip(outline, outline[1:])],
                    'black', label='paper boundary',
                )
            sizing_strokes = strokes + [outline]
        box = bounds(sizing_strokes)
        size = box[1] - box[0]
        candidates = []
        if max_width is not None and size[0] > 1e-12:
            candidates.append(max_width / size[0])
        if max_height is not None and size[1] > 1e-12:
            candidates.append(max_height / size[1])
        if not candidates:
            raise ValueError('Requested sizing dimension has zero extent; use height for a vertical line or width for a horizontal line')
        return strokes, box, min(candidates), lines, outline

    _, _, scale, _, _ = geometry(1e-3)
    for _ in range(8):
        # Half the budget leaves room for final scaling and coordinate serialization.
        fitted_tolerance = tolerance / (2 * scale)
        strokes, box, final_scale, lines, outline = geometry(fitted_tolerance)
        if final_scale * fitted_tolerance <= tolerance * .75:
            scale = final_scale
            break
        scale = final_scale
    else:
        raise ValueError('Physical sizing did not converge; check the pattern dimensions')
    center = (box[0] + box[1]) / 2
    strokes = [s.transformed(np.eye(2)*scale, -center*scale) for s in strokes]
    strokes = [replace(s, opacity=angle/180 if s.color in ('red', 'blue') else 1.) for s in strokes]
    design_size = (box[1] - box[0]) * scale
    warnings = []
    if enabled and boundary_shape == 'pattern':
        outline = outline.transformed(np.eye(2)*scale, -center*scale)
        page = bounds([outline])
        polygon = boundary_polygon(outline, tolerance / 4)
        clipped = []
        for stroke in strokes:
            pieces = [piece for s in stroke.segments for piece in clip_polygon(s, polygon, include_boundary=False)]
            if pieces:
                clipped.append(replace(stroke, segments=pieces))
        if not clipped:
            raise ValueError('The pattern outline clips away the entire pattern')
        strokes = clipped
        strokes.append(outline)
    elif enabled:
        margin = length_mm(boundary.get('margin', 0), 'boundary.margin', allow_zero=True)
        page_size = np.array([length_mm(boundary['width'], 'boundary.width') if 'width' in boundary else design_size[0] + 2*margin,
                              length_mm(boundary['height'], 'boundary.height') if 'height' in boundary else design_size[1] + 2*margin])
        if np.any(page_size <= 1e-9):
            raise ValueError('A zero-area boundary needs explicit width and height, or a positive margin')
        page = np.array([-page_size/2, page_size/2])
        clipped = []
        for stroke in strokes:
            pieces = [piece for s in stroke.segments for piece in clip_segment(s, page)]
            if pieces:
                clipped.append(replace(stroke, segments=pieces))
        if not clipped:
            raise ValueError('The boundary clips away the entire pattern')
        strokes = clipped
        a, b = page
        corners = [a, (b[0], a[1]), b, (a[0], b[1]), a]
        strokes.append(Stroke([Segment([p, q]) for p, q in zip(corners, corners[1:])], 'black', label='paper boundary'))
        if np.any(design_size > page_size + 1e-8):
            warnings.append('Geometry outside the centered paper boundary was clipped.')
    else:
        # Give zero-height/width drawings a usable SVG viewport without adding a boundary.
        page_size = np.maximum(design_size, 1.0)
        page = np.array([-page_size/2, page_size/2])
        warnings.append('Boundary disabled: no clipping is applied. Simulator import may need a paper outline.')
    strokes, removed, conflicts = deduplicate(strokes)
    if conflicts:
        warnings.append(f'{conflicts} coincident segment(s) have different assignments; inspect before scoring or simulation.')
    return Project(name, strokes, page, tolerance, stroke_width, scale, lines, warnings, removed)
