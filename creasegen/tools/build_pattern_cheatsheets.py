"""Build visual parameter references using the actual CreaseGen generators."""

import argparse
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
import sys
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Arc, PathPatch, Polygon
from matplotlib.path import Path as PlotPath
import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from creasegen_core import build_project, load_config  # noqa: E402
from creasegen_core.validation import COLORS  # noqa: E402

INK = "#182d40"
MUTED = "#516475"
RULE = "#dce3e8"


@dataclass
class Comparison:
    title: str
    note: str
    key: str
    values: list[Any]
    fixed: dict[str, Any] = field(default_factory=dict)


@dataclass
class Sheet:
    slug: str
    title: str
    generator: str
    baseline: dict[str, Any]
    baseline_text: str
    comparisons: list[Comparison]
    footer: str


def literal(value: Any) -> str:
    """Render the numeric and boolean settings used here as TOML values."""
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def draw(ax, config):
    "Render exact line/cubic paths after the real sizing/clipping pipeline."
    config = deepcopy(config)
    config["output"] = {
        "width": "100mm",
        "height": "100mm",
        "tolerance": "0.01mm",
    }
    project = build_project(config)
    for stroke in project.strokes:
        vertices, codes, last = [], [], None
        for segment in stroke.segments:
            if last is None or np.linalg.norm(last - segment.start) > 1e-8:
                vertices.append(segment.start)
                codes.append(PlotPath.MOVETO)
            vertices.extend(segment.points[1:])
            straight = len(segment.points) == 2
            code = PlotPath.LINETO if straight else PlotPath.CURVE4
            codes.extend([code] * (len(segment.points) - 1))
            last = segment.end
        ax.add_patch(
            PathPatch(
                PlotPath(vertices, codes),
                fill=False,
                color=COLORS[stroke.color],
                linewidth=0.9,
            )
        )
    low, high = project.page
    padding = float(np.max(high - low)) * 0.045
    ax.set_xlim(low[0] - padding, high[0] + padding)
    ax.set_ylim(low[1] - padding, high[1] + padding)
    ax.set_aspect("equal")
    ax.axis("off")


def heading(fig, title, subtitle, baseline):
    fig.text(
        0.045,
        0.976,
        title,
        fontsize=23,
        color=INK,
        weight="bold",
        va="top",
    )
    fig.text(
        0.045,
        0.942,
        subtitle,
        fontsize=10.5,
        color=MUTED,
        va="top",
        linespacing=1.5,
    )
    fig.text(
        0.045,
        0.900,
        baseline,
        fontsize=9.4,
        color=INK,
        va="top",
        fontfamily="DejaVu Sans Mono",
        linespacing=1.5,
    )


def footer(fig, note):
    fig.text(
        0.045,
        0.059,
        note,
        fontsize=9.5,
        color=MUTED,
        va="top",
        linespacing=1.5,
    )
    fig.text(
        0.045,
        0.021,
        "Red = mountain; blue = valley; black = cut outline. "
        "Reference artwork, not a cutting file.",
        fontsize=9,
        color=INK,
    )


def comparison_sheet(sheet: Sheet):
    if sheet.generator == "ammonite":
        fig = plt.figure(figsize=(12, 22.5), facecolor="white")
        panels, geometry = fig.subfigures(
            2,
            1,
            height_ratios=(14.5, 8),
            hspace=0,
        )
        comparison_panels(sheet, panels)
        ammonite_geometry(geometry)
    else:
        fig = plt.figure(figsize=(12, 14.5), facecolor="white")
        comparison_panels(sheet, fig)
    return fig


def comparison_panels(sheet: Sheet, fig):
    heading(
        fig,
        sheet.title,
        f"Change the shown setting in [pattern.{sheet.generator}]. "
        "Each row starts from the baseline below.\n"
        "Previews are fitted independently; compare shapes. "
        "Set final physical size in [output].",
        sheet.baseline_text,
    )
    for row, comparison in enumerate(sheet.comparisons):
        top = 0.835 - row * 0.187
        fig.text(
            0.045,
            top,
            comparison.title,
            fontsize=12,
            color=INK,
            weight="bold",
            va="top",
        )
        fig.text(
            0.045,
            top - 0.018,
            comparison.note,
            fontsize=9.4,
            color=MUTED,
            va="top",
        )
        columns = len(comparison.values)
        width = 0.91 / columns
        for col, value in enumerate(comparison.values):
            x = 0.045 + col * width
            fig.text(
                x + 0.012,
                top - 0.041,
                f"{comparison.key} = {literal(value)}",
                fontsize=10,
                color=INK,
                va="top",
                fontfamily="DejaVu Sans Mono",
            )
            ax = fig.add_axes((x + 0.01, top - 0.172, width - 0.025, 0.115))
            settings = sheet.baseline | comparison.fixed
            settings[comparison.key] = value
            boundary: dict[str, Any] = {"enabled": True}
            if sheet.generator in ("ammonite", "whirlpool"):
                boundary["shape"] = "pattern"
            draw(
                ax,
                {
                    "name": "reference",
                    "pattern": {sheet.generator: settings},
                    "boundary": boundary,
                },
            )
        fig.add_artist(
            plt.Line2D(
                [0.045, 0.955],
                [top - 0.179] * 2,
                transform=fig.transSubfigure,
                color=RULE,
                lw=0.7,
            )
        )
    footer(fig, sheet.footer)


def ammonite_geometry(fig):
    """Explain one mirrored row using the construction's A/B/C/D labels."""
    fig.text(
        0.045,
        0.94,
        "Triangle geometry  /  building the next row",
        fontsize=22,
        color=INK,
        weight="bold",
        va="top",
    )
    fig.text(
        0.045,
        0.885,
        "ca = central_angle_degrees     sa = spirality_degrees\n"
        "Construction for spacing_multiplier = 1; all angles are in degrees.",
        fontsize=11,
        color=MUTED,
        va="top",
        linespacing=1.6,
    )
    ax = fig.add_axes((0.035, 0.18, 0.43, 0.61))
    # A 60/30-degree example separates the angle labels for readability.
    ca, sa, u = 60, 30, 1
    gamma = 90 - ca / 2 - sa
    diagonal = u * np.sin(np.radians(90 + ca / 2))
    diagonal /= np.sin(np.radians(gamma))
    a, b = np.array([0.0, 0.0]), np.array([u, 0.0])
    d = diagonal * np.array([np.cos(np.radians(sa)), -np.sin(np.radians(sa))])
    c = np.array([0.0, d[1]])
    tip = np.array([0.0, u / np.tan(np.radians(ca / 2))])
    mirror = np.array([-1, 1])

    def line(points, color, **kwargs):
        ax.plot(*np.array(points).T, color=color, lw=1.8, **kwargs)

    ax.add_patch(Polygon([a, b, d], color="#e9f1fc"))
    ax.add_patch(Polygon([a, c, d], color="#fff0eb"))
    line([d * mirror, tip, d], INK)
    line([b * mirror, b], COLORS["blue"])
    line([d * mirror, a, d], COLORS["red"])
    line([d * mirror, d], COLORS["blue"])
    line([tip, c], COLORS["blue"], linestyle=(0, (4, 4)), alpha=0.65)
    for point, label, offset in (
        (a, "A", (-15, 10)),
        (b, "B", (13, 2)),
        (c, "C", (-12, -15)),
        (d, "D", (13, -7)),
    ):
        ax.plot(*point, "o", color=INK, ms=4)
        ax.annotate(
            label,
            point,
            xytext=offset,
            textcoords="offset points",
            fontsize=13,
            color=INK,
        )
    for center, radius, first, last in (
        (tip, 0.3, 240, 300),
        (a, 0.27, -sa, 0),
        (b, 0.22, 180, 300),
        (d, 0.25, 120, 150),
    ):
        ax.add_patch(
            Arc(
                center,
                2 * radius,
                2 * radius,
                theta1=first,
                theta2=last,
                color=MUTED,
            )
        )
    ax.text(0, tip[1] - 0.48, "ca", ha="center", color=INK, fontsize=12)
    ax.text(0.34, -0.12, "sa", color=INK, fontsize=12)
    ax.text(0.55, 0.07, "u", color=INK, fontsize=12)
    ax.text(0.65, c[1] - 0.16, "u′", color=INK, fontsize=12)
    line([c + [0, 0.09], c + [0.09, 0.09], c + [0.09, 0]], MUTED)
    ax.set_aspect("equal")
    ax.set_xlim(-1.8, 1.85)
    ax.set_ylim(c[1] - 0.3, tip[1] + 0.1)
    ax.axis("off")
    fig.text(
        0.05,
        0.14,
        "Isosceles construction, mirrored about AC.\n"
        "The apex illustrates ca; the exported tip has its own cut outline.",
        fontsize=9.5,
        color=MUTED,
        linespacing=1.5,
    )

    notes = [
        (0.78, "Isosceles triangle", True),
        (
            0.735,
            r"$180^\circ = ca + 2x\quad\Rightarrow\quad" r"x = 90^\circ-ca/2$",
            False,
        ),
        (0.67, "Triangle ABD", True),
        (0.625, r"$\angle BAD=sa,\quad\angle ABD=90^\circ+ca/2$", False),
        (0.58, r"$\angle ADB=\gamma=90^\circ-ca/2-sa$", False),
        (0.515, "Law of sines", True),
        (
            0.46,
            r"$\frac{AB}{\sin\gamma}="
            r"\frac{AD}{\sin(90^\circ+ca/2)}=\frac{BD}{\sin(sa)}$",
            False,
        ),
        (0.375, "Right triangle ACD → next row", True),
        (0.33, r"$\angle CAD=90^\circ-sa,\quad\angle ADC=sa$", False),
        (0.285, r"$AD=u\,\frac{\sin(90^\circ+ca/2)}{\sin\gamma}$", False),
        (0.22, r"$AC=AD\sin(sa),\quad u'=CD=AD\cos(sa)$", False),
    ]
    for y, text, bold in notes:
        fig.text(
            0.50,
            y,
            text,
            fontsize=12 if bold else 13,
            color=INK,
            weight="bold" if bold else "normal",
            va="top",
        )
    fig.text(
        0.50,
        0.15,
        "Use C as the next A, D as the next B, and repeat.\n"
        "Require ca > 0, sa > 0 and ca/2 + sa < 90°.\n"
        "Spacing ≠ 1 shifts the next row; this sketch assumes aligned rows.",
        fontsize=9.3,
        color=MUTED,
        va="top",
        linespacing=1.6,
    )
    fig.text(
        0.045,
        0.035,
        "Blue = transverse creases; red = diagonals. "
        "Dashed axis: centerline = true uses cross_color (blue by default).",
        fontsize=10,
        color=INK,
    )


def sheets() -> list[Sheet]:
    sine = {
        "length": 6.283185,
        "rows": 2,
        "amplitude": 0.25,
        "frequency": 1,
        "angle_degrees": 30,
        "normalize": True,
        "crop_to_last_row": True,
    }
    assembly = sine | {
        "rows": 4,
        "amplitude": 0.35,
        "angle_degrees": 20,
        "normalize": False,
        "crop_to_last_row": False,
        "align_starts": True,
        "start_step": 0,
        "length_step": 0,
    }
    return [
        Sheet(
            "yoshi-wave-cheatsheet",
            "Yoshimura sines  /  wave controls",
            "yoshimura_sines",
            sine,
            "length=6.283185  rows=2  amplitude=0.25  frequency=1\n"
            "angle_degrees=30  normalize=true  crop_to_last_row=true",
            [
                Comparison(
                    "Wave height",
                    "Zero amplitude gives exact straight lines.",
                    "amplitude",
                    [0, 0.25, 0.6],
                ),
                Comparison(
                    "Wave frequency",
                    "Radians per pattern unit: cycles = frequency * length "
                    "/ (2*pi).",
                    "frequency",
                    [0.5, 1, 2],
                ),
                Comparison(
                    "Diagonal angle",
                    "Also changes row separation and the diagonal's "
                    "unrotated length.",
                    "angle_degrees",
                    [15, 30, 50],
                ),
                Comparison(
                    "Diagonal frequency rule",
                    "true uses frequency/cos(angle); false uses frequency. "
                    "This is not equal-cycle normalization.",
                    "normalize",
                    [False, True],
                ),
            ],
            "Start from patterns/yoshi_sines/acorns.toml; replace its "
            "settings with the baseline above.\n"
            "Analytic sines use no [kernel]. Curves are fitted to cubic "
            "Beziers at output.tolerance.",
        ),
        Sheet(
            "yoshi-layout-cheatsheet",
            "Yoshimura sines  /  rows, phase and crop",
            "yoshimura_sines",
            assembly,
            "length=6.283185  rows=4  amplitude=0.35  frequency=1  "
            "angle_degrees=20\n"
            "normalize=false  align_starts=true  start_step=0  "
            "length_step=0  crop_to_last_row=false",
            [
                Comparison(
                    "Repeat sets",
                    "Each set contains two horizontal curves and two "
                    "rotated diagonals.",
                    "rows",
                    [1, 3, 6],
                ),
                Comparison(
                    "Progressive phase",
                    "align_starts=true keeps row origins aligned while "
                    "each row's sine phase advances.",
                    "start_step",
                    [0, 0.785398, 1.570796],
                ),
                Comparison(
                    "Taper the row lengths",
                    "Row i has length + (rows-i)*length_step, starting at "
                    "i=0; the first row is longest.",
                    "length_step",
                    [0, 1, 2],
                ),
                Comparison(
                    "Crop to the final row's x span",
                    "For this row only: length_step=1, start_step=1, "
                    "align_starts=false.",
                    "crop_to_last_row",
                    [False, True],
                    {"length_step": 1, "start_step": 1, "align_starts": False},
                ),
            ],
            "Related files: patterns/yoshi_sines/phase_shift.toml and "
            "shifting_lengths.toml.\n"
            "start/start_step are pattern units; horizontal phase = "
            "frequency*start. starts=[...] sets each row explicitly.",
        ),
        Sheet(
            "whirlpool-cheatsheet",
            "Fuse whirlpools  /  triangle rows",
            "whirlpool",
            {
                "polygon_sides": 4,
                "rotation_degrees": 20,
                "spirality_degrees": 40,
                "layers": 8,
            },
            "polygon_sides=4  rotation_degrees=20  spirality_degrees=40  "
            "layers=8\n"
            '[boundary] enabled=true, shape="pattern"  |  '
            "initial_length=10 (default)",
            [
                Comparison(
                    "Triangles across each row",
                    "polygon_sides also changes the basic triangle's angles.",
                    "polygon_sides",
                    [3, 4, 5],
                ),
                Comparison(
                    "Rotation step",
                    "Default angle offsets are i*rotation_degrees; the "
                    "triangle shape also changes.",
                    "rotation_degrees",
                    [0, 10, 30],
                ),
                Comparison(
                    "Spirality angle",
                    "Changes the basic triangle and how successive rows "
                    "grow or shrink.",
                    "spirality_degrees",
                    [20, 40, 60],
                ),
                Comparison(
                    "Number of rows",
                    "Additional layers continue the construction; final "
                    "sizing still fits the whole outline.",
                    "layers",
                    [4, 8, 12],
                ),
            ],
            "Start from patterns/fuse_spirals/whirlpool_square.toml. Red "
            "AC+BC / blue AB are the default assignments.\n"
            "Use cross_color and diagonal_color to change them. Verify the "
            "intended folds before scoring.",
        ),
        Sheet(
            "ammonite-cheatsheet",
            "Fuse ammonites  /  growth and spacing",
            "ammonite",
            {
                "central_angle_degrees": 30,
                "spirality_degrees": 15,
                "layers": 12,
                "spacing_multiplier": 1,
            },
            "central_angle_degrees=30  spirality_degrees=15  layers=12  "
            "spacing_multiplier=1\n"
            '[boundary] enabled=true, shape="pattern"  |  '
            "initial_length=1  centerline=false",
            [
                Comparison(
                    "Central angle",
                    "Controls expansion through the mirrored triangles.",
                    "central_angle_degrees",
                    [15, 30, 45],
                ),
                Comparison(
                    "Spirality angle",
                    "Changes diagonal slope and growth. Keep "
                    "central_angle_degrees/2 + spirality_degrees < 90.",
                    "spirality_degrees",
                    [10, 15, 25],
                ),
                Comparison(
                    "Centerline",
                    "Joins the central angle points using cross_color "
                    "(blue by default), from the tip to the wide cut edge.",
                    "centerline",
                    [False, True],
                ),
                Comparison(
                    "Spacing multiplier",
                    "Shifts both the centerline advance and outer points. "
                    "Transverse creases may end inside the outline.",
                    "spacing_multiplier",
                    [1, 2],
                ),
            ],
            "Start from patterns/fuse_spirals/ammonite_spaced.toml; set "
            "spacing_multiplier=1 for the baseline.\n"
            "layers sets the number of crease rows (12 shown). "
            "Blue transverse / red diagonal creases are the defaults.",
        ),
    ]


def lang_sheet():
    fig = plt.figure(figsize=(12, 14.5), facecolor="white")
    heading(
        fig,
        "Lang tilings  /  text recipes",
        "Use patterns/lang_tiling/*.toml. Each panel shows an actual "
        "bundled example.\n"
        "Text excerpts below are rounded and incomplete; open the named "
        "TOML for the full pattern.",
        "[kernel] width=1, height=1  |  Fw,h rises; Sw,h falls; h moves "
        "the next row\n"
        "For a unit horizontal span, diagonal height = tan(angle). TOML "
        "stores the numeric value.",
    )
    examples = [
        (
            "Miura: shallow diagonals",
            "miura_15",
            "S1,0.267949 F1,0.267949\nh0.267949; repeat count = 4",
            "15 degrees. Red dividers; blue zigzags.",
        ),
        (
            "Miura: steep diagonals",
            "miura_60",
            "S1,1.732051 F1,1.732051\nh1.732051; repeat count = 4",
            "60 degrees. Change diagonals, h and dividers together.",
        ),
        (
            "Yoshimura: crossed rows",
            "yoshimura_60",
            "S1,1.732051 F1,1.732051 h0\nF1,1.732051 S1,1.732051 h1.732051",
            "h0 keeps the paired zigzags on one baseline.",
        ),
        (
            "Huffman: alternating heights",
            "huffman",
            "S1,1 F1,1 ... h0.5\nF1,0.5 S1,0.5 ... h1",
            "Different rises and spacing in the two-row repeat.",
        ),
        (
            "Miura: gradually changing angle",
            "miura_shift",
            "S1,1 F1,1  ->  S1,0.087489 F1,0.087489\n45 down to 5 degrees; "
            "alternating colors",
            "Explicit rows change slope, spacing and dividers.",
        ),
        (
            "Chicken wire: alternating zigzags",
            "chicken_wire_60",
            "S1,1.732051 F1,1.732051 ... h2\nF1,1.732051 S1,1.732051 ... h2",
            "Experimental layout with crossings; inspect before folding.",
        ),
    ]
    for i, (title, name, code, note) in enumerate(examples):
        row, col = divmod(i, 2)
        x, top = 0.045 + col * 0.465, 0.835 - row * 0.249
        fig.text(
            x,
            top,
            title,
            fontsize=12,
            color=INK,
            weight="bold",
            va="top",
        )
        fig.text(
            x,
            top - 0.021,
            f"{name}.toml",
            fontsize=9.5,
            color=MUTED,
            va="top",
        )
        fig.text(
            x,
            top - 0.042,
            code,
            fontsize=9.1,
            color=INK,
            fontfamily="DejaVu Sans Mono",
            va="top",
            linespacing=1.4,
        )
        ax = fig.add_axes((x + 0.015, top - 0.214, 0.415, 0.135))
        draw(ax, load_config(BASE / f"patterns/lang_tiling/{name}.toml"))
        fig.text(x, top - 0.224, note, fontsize=9, color=MUTED, va="top")
    footer(
        fig,
        "count repeats the operation's whole line block. If changing "
        "rows/columns, update the vertical dividers too.\n"
        "Previews fit independently; "
        "several examples have diagnostic, incomplete fold assignments.",
    )
    return fig


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=BASE / "docs")
    parser.add_argument(
        "--svg",
        action="store_true",
        help="also write vector SVG reference sheets",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plt.switch_backend("Agg")
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "svg.fonttype": "none",
            "svg.hashsalt": "creasegen-pattern-cheatsheets",
        }
    )
    figures = [("lang-tiling-cheatsheet", lang_sheet())]
    figures.extend((s.slug, comparison_sheet(s)) for s in sheets())
    with PdfPages(
        args.output_dir / "pattern-families-cheatsheets.pdf",
        metadata={"Title": "CreaseGen pattern families", "CreationDate": None},
    ) as pdf:
        for slug, fig in figures:
            fig.savefig(args.output_dir / f"{slug}.png", dpi=160)
            if args.svg:
                fig.savefig(
                    args.output_dir / f"{slug}.svg",
                    metadata={"Date": None},
                )
            pdf.savefig(fig)
            plt.close(fig)
    destination = args.output_dir.resolve()
    print(f"Five cheatsheets and printable PDF saved to {destination}")


if __name__ == "__main__":
    main()
