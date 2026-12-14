"""The pattern language and declarative TOML construction operations."""
import math

import numpy as np

from .geometry import Segment, Stroke, clip_segment, rotation


COLORS = {'red': '#ff0000', 'blue': '#0000ff', 'black': '#000000',
          'green': '#00ff00', 'yellow': '#ffff00', 'magenta': '#ff00ff'}


def only_keys(table, allowed, context):
    if not isinstance(table, dict):
        raise ValueError(f'{context} must be a TOML table')
    extra = set(table) - set(allowed)
    if extra:
        raise ValueError(f'{context}: unknown setting(s): {", ".join(sorted(extra))}')


def number(value, context):
    if isinstance(value, bool):
        raise ValueError(f'{context} must be a finite number')
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f'{context} must be a finite number')
    return value


def count(value, context):
    n = number(value, context)
    if not n.is_integer() or not 1 <= n <= 10000:
        raise ValueError(f'{context} must be an integer from 1 to 10000')
    return int(n)


def pair(value, context):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f'{context} must be [x, y]')
    return np.array([number(v, context) for v in value])


def line_list(value, context):
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError(f'{context} must be an array of pattern strings')
    return value


def color_name(value):
    value = 'black' if value == 'blk' else value
    if value not in COLORS:
        raise ValueError(f'Unknown color {value!r}; use {", ".join(COLORS)}')
    return value


def phase_segments(segments, shift, period):
    """Shift left and wrap in a fixed x interval; gaps move with the geometry."""
    if period <= 0:
        raise ValueError('o requires a positive row width')
    for s in segments:
        if np.any(np.diff(s.points[:, 0]) < -1e-9):
            raise ValueError('o requires a forward-moving row; apply phase before rotation and avoid x- backtracking')
    shift %= period
    if shift < 1e-12:
        return segments
    result = []
    box = ((0, -math.inf), (period, math.inf))
    for offset in (-shift, period-shift):
        for s in segments:
            result.extend(clip_segment(s.transformed(offset=(offset, 0)), box))
    return result


def interpret_line(line, kernel, tolerance):
    if not isinstance(line, str):
        raise ValueError('Each pattern line must be text')
    segments, cursor, connected = [], np.zeros(2), False
    color, height, phase, opacity = 'black', kernel.height, 0., 1.
    rotated = False
    for token in line.split('#', 1)[0].split():
        if token in COLORS or token == 'blk':
            color = color_name(token)
            continue
        local_phase = None
        if '@' in token:
            token, phase_text = token.split('@', 1)
            local_phase = number(phase_text, 'motif phase')
            if not token or token[0] not in 'AaUu':
                raise ValueError('Local @phase is supported on the periodic A/a/U/u motifs')
        symbol = token[0]
        if symbol not in 'AaBbCcUu-|xF SfsohHr*'.replace(' ', ''):
            raise ValueError(f'Unknown token {token!r}')
        try:
            values = [number(v, token) for v in token[1:].split(',')] if len(token) > 1 else [1.]
        except (ValueError, TypeError) as error:
            raise ValueError(f'Invalid arguments in {token!r}: {error}') from error
        if symbol in 'hHo':
            if len(values) != 1:
                raise ValueError(f'{token!r} takes one number')
            if symbol == 'o':
                phase = values[0] * kernel.width / 2
            else:
                height = values[0] * (kernel.height if symbol == 'h' else 1)
            continue
        if symbol == 'r':
            if len(values) not in (1, 3):
                raise ValueError('Rotation syntax is rANGLE or rANGLE,CENTER_X,CENTER_Y')
            if phase:
                if rotated:
                    raise ValueError('Apply o before rotation; a rotated row cannot be phase-wrapped')
                segments = phase_segments(segments, phase, cursor[0])
                phase = 0.
            center = np.array(values[1:]) if len(values) == 3 else np.zeros(2)
            matrix = rotation(values[0])
            offset = center - matrix @ center
            segments = [s.transformed(matrix, offset) for s in segments]
            cursor = matrix @ cursor + offset
            rotated = True
            continue
        if len(values) not in (1, 2):
            raise ValueError(f'{token!r} takes a scalar or WIDTH,HEIGHT')
        sx, sy = (values * 2) if len(values) == 1 else values
        if symbol == 'x':
            if len(values) != 1:
                raise ValueError('A gap takes one width multiplier')
            cursor = np.array([cursor[0] + sx * kernel.width, 0.])
            connected = False
            continue
        if symbol in 'AaBbCcUu':
            # Only the y error is nonzero for analytic kernels; x is linear in t.
            pieces = kernel.motif(symbol, tolerance / max(abs(sy), 1e-12))
            pieces = [s.transformed(np.diag([sx, sy])) for s in pieces]
            if local_phase is not None:
                pieces = phase_segments(pieces, local_phase*sx*kernel.width, sx*kernel.width)
        elif symbol == '-':
            pieces = [Segment([(0, 0), (sx * kernel.width, 0)])]
        elif symbol in '|*':
            pieces = [Segment([(0, 0), (0, sy * kernel.height / (20 if symbol == '*' else 1))])]
        elif symbol in 'Ff':
            pieces = [Segment([(0, 0), (sx * kernel.width, sy * kernel.height)])]
        else:
            pieces = [Segment([(0, sy * kernel.height), (sx * kernel.width, 0)])]
        pieces = [s.transformed(offset=(cursor[0], 0)) for s in pieces]
        # Like the notebook, symbols are anchored to the row baseline, not the last y.
        if connected and np.linalg.norm(cursor - pieces[0].start) > 1e-10:
            segments.append(Segment([cursor, pieces[0].start]))
        segments.extend(pieces)
        cursor, connected = pieces[-1].end.copy(), True
    if phase:
        if rotated:
            raise ValueError('Apply o before rotation; a rotated row cannot be phase-wrapped')
        segments = phase_segments(segments, phase, cursor[0])
    return Stroke(segments, color, opacity, line), height, cursor


def interpret_tess(name, pattern, kernel, tolerance=1e-4):
    """Pure geometry API, preserving the notebook's first three argument meanings."""
    result, y = [], 0.
    for index, line in enumerate(pattern, 1):
        if not line.split('#', 1)[0].strip():
            continue
        try:
            stroke, height, _ = interpret_line(line, kernel, tolerance)
        except ValueError as error:
            raise ValueError(f'{name}, line {index}: {error}') from error
        result.append(stroke.transformed(offset=(0, y)))
        y -= height
    return result


def expand_pattern(table, kernel, tolerance):
    only_keys(table, {'lines', 'operations'}, 'pattern')
    result = list(line_list(table.get('lines', []), 'pattern.lines'))
    operations = table.get('operations', [])
    if not isinstance(operations, list):
        raise ValueError('pattern.operations must be an array of tables')
    for index, op in enumerate(operations, 1):
        context = f'pattern.operations[{index}]'
        if not isinstance(op, dict):
            raise ValueError(f'{context} must be a table')
        kind = op.get('kind')
        if kind == 'repeat':
            only_keys(op, {'kind', 'lines', 'count'}, context)
            result.extend(line_list(op.get('lines', []), context+'.lines') * count(op.get('count', 1), context+'.count'))
        elif kind == 'rows':
            only_keys(op, {'kind', 'motif', 'repeats', 'count', 'colors', 'spacing', 'phase', 'phase_step', 'phase_every', 'prefix', 'suffix'}, context)
            motif = op.get('motif', 'b B')
            repeats = count(op.get('repeats', 1), context+'.repeats')
            n = count(op.get('count', 1), context+'.count')
            colors = op.get('colors', ['red', 'blue'])
            if not isinstance(colors, list) or not colors:
                raise ValueError(f'{context}.colors must be a nonempty array')
            colors = [color_name(c) for c in colors]
            every = count(op.get('phase_every', 1), context+'.phase_every')
            spacing = number(op.get('spacing', 1), context+'.spacing')
            phase = number(op.get('phase', 0), context+'.phase')
            step = number(op.get('phase_step', 0), context+'.phase_step')
            for i in range(n):
                result.append(f'{colors[i % len(colors)]} {op.get("prefix", "")} '
                              + (motif+' ') * repeats
                              + f'{op.get("suffix", "")} o{phase + (i//every)*step} h{spacing}')
        elif kind == 'radial':
            only_keys(op, {'kind', 'motif', 'repeats', 'center', 'start_angle', 'sweep', 'color', 'splits', 'splits_color'}, context)
            n = count(op.get('repeats', 8), context+'.repeats')
            motif = op.get('motif', 'A')
            color = color_name(op.get('color', 'red'))
            sweep = number(op.get('sweep', 360), context+'.sweep')
            if sweep == 0:
                raise ValueError('radial.sweep must not be zero')
            angle = number(op.get('start_angle', 0), context+'.start_angle')
            center = op.get('center', 'auto')
            if isinstance(center, str) and center == 'auto':
                base, _, _ = interpret_line(motif, kernel, tolerance)
                if not base.segments or n < 3 or abs(abs(sweep)-360) > 1e-8:
                    raise ValueError('Automatic center requires a drawable motif, at least 3 repeats, and a full circle')
                a, b = base.segments[0].start, base.segments[-1].end
                chord = b - a
                if np.linalg.norm(chord) < 1e-10:
                    raise ValueError('Automatic center requires different motif endpoints')
                center = (a+b)/2 + np.array([-chord[1], chord[0]]) / (2*math.tan(math.radians(sweep/n)/2))
            else:
                center = pair(center, context+'.center')
            splits = number(op.get('splits', 0), context+'.splits')
            split_color = color_name(op.get('splits_color', color))
            for i in range(n):
                transform = f'r{angle+i*sweep/n},{center[0]},{center[1]} h0'
                result.append(f'{color} {motif} {transform}')
                if splits:
                    result.append(f'{split_color} |{splits} r{-sweep/n/2} {transform}')
        elif kind == 'rotate_snip':
            only_keys(op, {'kind', 'motif', 'angle', 'sweep', 'advance', 'color'}, context)
            motif = op.get('motif', 'A U A')
            angle = number(op.get('angle', 30), context+'.angle')
            sweep = number(op.get('sweep', 360), context+'.sweep')
            if angle == 0 or sweep <= 0:
                raise ValueError('rotate_snip needs a nonzero angle and positive sweep')
            n = count(math.ceil(sweep/abs(angle) - 1e-12), context+'.copies')
            _, _, cursor = interpret_line(motif, kernel, tolerance)
            advance = number(op.get('advance', -cursor[0]/kernel.width*math.cos(math.radians(angle))), context+'.advance')
            color = color_name(op.get('color', 'red'))
            result.append(color+' '+(motif+f' r{angle} x{advance} ')*n+'h0')
        else:
            raise ValueError(f'{context}: kind must be repeat, rows, radial, or rotate_snip')
        if len(result) > 20000 or sum(map(len, result)) > 2000000:
            raise ValueError('Pattern expansion is too large; reduce repetition counts')
    return result
