"""Build visual parameter references using the actual CreaseGen generators."""

import argparse
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
import sys
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import PathPatch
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
    fig = plt.figure(figsize=(12, 14.5), facecolor="white")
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
                transform=fig.transFigure,
                color=RULE,
                lw=0.7,
            )
        )
    footer(fig, sheet.footer)
    return fig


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
                    "Rotation step (old rho)",
                    "Default angle offsets are i*rotation_degrees; the "
                    "triangle shape also changes.",
                    "rotation_degrees",
                    [0, 10, 30],
                ),
                Comparison(
                    "Spirality angle (old sigma)",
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
            "AC / blue AB+BC are provisional assignments.\n"
            "Use cross_color and diagonal_color to change them. Verify the "
            "intended folds; the original plots had black edges.",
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
            "initial_length=1 (default)",
            [
                Comparison(
                    "Central angle (old ca)",
                    "Controls expansion through the mirrored triangles.",
                    "central_angle_degrees",
                    [15, 30, 45],
                ),
                Comparison(
                    "Spirality angle (old sa)",
                    "Changes diagonal slope and growth. Keep "
                    "central_angle_degrees/2 + spirality_degrees < 90.",
                    "spirality_degrees",
                    [10, 15, 25],
                ),
                Comparison(
                    "Number of crease layers",
                    "More layers extend the construction; automatic sizing "
                    "makes the early layers look smaller.",
                    "layers",
                    [6, 12, 20],
                ),
                Comparison(
                    "Your spacing extension (old distmult)",
                    "Shifts both the centerline advance and outer points. "
                    "Transverse creases may end inside the outline.",
                    "spacing_multiplier",
                    [0.75, 1, 2],
                ),
            ],
            "Start from patterns/fuse_spirals/ammonite_spaced.toml; set "
            "spacing_multiplier=1 for the baseline.\n"
            "These are the straight FuseSpirals/ammonite.py patterns. "
            "Curved/asymmetric Turbinator shells are separate.",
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
            "Notebook experiment with crossings; inspect before folding.",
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
        "Previews fit independently. Notebook colors are preserved; "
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
