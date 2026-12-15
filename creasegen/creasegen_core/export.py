"""Direct SVG export and optional previews of the exact same geometry."""
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from .validation import COLORS


SVG = 'http://www.w3.org/2000/svg'
LABELS = {'red': 'mountain-score', 'blue': 'valley-score', 'black': 'boundary-cut',
          'green': 'slit-cut', 'yellow': 'facet-guide', 'magenta': 'undriven-score'}
ET.register_namespace('', SVG)


def coordinates(project, points):
    return (points - (project.page[0][0], project.page[1][1])) * (1, -1)


def path_data(project, segments):
    commands, last = [], None
    for s in segments:
        p = coordinates(project, s.points)
        if last is None or np.linalg.norm(last-p[0]) > 1e-8:
            commands.append('M ' + ' '.join(f'{v:.8f}' for v in p[0]))
        commands.append(('L ' if len(p) == 2 else 'C ') + ' '.join(f'{v:.8f}' for v in p[1:].flat))
        last = p[-1]
    return ' '.join(commands)


def write_svg(project, path, target='simulator'):
    if target not in ('simulator', 'cricut'):
        raise ValueError('SVG target must be simulator or cricut')
    size = project.page[1] - project.page[0]
    root = ET.Element(f'{{{SVG}}}svg', {'version': '1.1', 'width': f'{size[0]:.8f}mm',
                     'height': f'{size[1]:.8f}mm', 'viewBox': f'0 0 {size[0]:.8f} {size[1]:.8f}'})
    ET.SubElement(root, f'{{{SVG}}}title').text = project.name
    ET.SubElement(root, f'{{{SVG}}}desc').text = (
        f'CreaseGen; cubic Bezier geometry; approximation tolerance {project.tolerance_mm:g} mm. '
        + ('Import with "crease pattern contains curves" enabled.' if target == 'simulator'
           else 'Set red and blue layers to Score in Design Space, then Attach to the cut boundary.'))
    groups = {}
    for index, stroke in enumerate(project.strokes):
        parent = root
        if target == 'cricut':
            if stroke.color == 'yellow':
                continue  # Simulation triangulation guides are not physical creases.
            if stroke.color not in groups:
                groups[stroke.color] = ET.SubElement(root, f'{{{SVG}}}g', {'id': LABELS[stroke.color]})
            parent = groups[stroke.color]
        ET.SubElement(parent, f'{{{SVG}}}path', {
            'id': f'{LABELS[stroke.color]}-{index+1}', 'd': path_data(project, stroke.segments),
            'fill': 'none', 'stroke': COLORS[stroke.color], 'stroke-width': f'{project.stroke_width_mm:g}',
            'stroke-opacity': f'{stroke.opacity if target == "simulator" else 1.:.8f}',
            'opacity': '1', 'stroke-linecap': 'round', 'stroke-linejoin': 'round'})
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def write_preview(project, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.path import Path as MplPath
    from matplotlib.patches import PathPatch

    fig, ax = plt.subplots(figsize=(9, 9))
    for stroke in project.strokes:
        vertices, codes, last = [], [], None
        for s in stroke.segments:
            if last is None or np.linalg.norm(last-s.start) > 1e-8:
                vertices.append(s.start)
                codes.append(MplPath.MOVETO)
            vertices.extend(s.points[1:])
            codes.extend([MplPath.LINETO if len(s.points) == 2 else MplPath.CURVE4] * (len(s.points)-1))
            last = s.end
        ax.add_patch(PathPatch(MplPath(vertices, codes), fill=False, color=COLORS[stroke.color], linewidth=.7))
    size = project.page[1] - project.page[0]
    padding = max(size) * .025
    ax.set_xlim(project.page[0][0]-padding, project.page[1][0]+padding)
    ax.set_ylim(project.page[0][1]-padding, project.page[1][1]+padding)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(f'{project.name} — {size[0]:.1f} × {size[1]:.1f} mm')
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
