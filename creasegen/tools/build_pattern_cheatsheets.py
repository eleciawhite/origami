"""Build visual parameter references using the actual CreaseGen generators."""

import argparse
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
import sys
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import Arc, PathPatch, Polygon
from matplotlib.path import Path as PlotPath
import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from creasegen_core import build_project, load_config  # noqa: E402
from creasegen_core.validation import COLORS  # noqa: E402
from creasegen_core.generators.elecia_shells.turbinator import generate  # noqa: E402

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
    if sheet.slug == "ammonite-cheatsheet":
        fig = plt.figure(figsize=(12, 22.5), facecolor="white")
        panels, geometry = fig.subfigures(2, 1, height_ratios=(14.5, 8), hspace=0)
        comparison_panels(sheet, panels)
        shell_geometry(geometry, sheet.baseline, "Ammonite baseline")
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
            if sheet.generator in ("elecia_shells", "whirlpool"):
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


def shell_geometry(fig, settings, caption):
    """Draw shared ABC geometry from the generator's first two straight rows."""
    settings = settings | dict(curve_scale=1, spacing_multiplier=1, layers=2,
                               kite_layers=0, half_shell=False, centerline=False, tip_crease=False)
    strokes, outline, _ = generate(settings)
    origin = strokes[1].segments[0].start.copy()
    rows = []
    for i in range(2):
        base, left, right = [s.segments[0].points - origin for s in strokes[3*i:3*i+3]]
        rows.append(dict(bl=base[0], br=base[1], a=left[0], cl=left[1], cr=right[1]))
    first, second = rows
    width = first["br"][0] - first["bl"][0]
    outline = outline - origin
    red = COLORS[settings.get("cross_color", "red")]
    blue = COLORS[settings.get("diagonal_color", "blue")]
    ax = fig.add_axes((0.04, 0.27, 0.92, 0.48))
    vertices = np.vstack([point for row in rows for point in row.values()])
    low, high = vertices.min(axis=0), vertices.max(axis=0)
    for i, row in enumerate(rows):
        for side in ("l", "r"):
            ax.add_patch(Polygon([row["a"], row["b"+side], row["c"+side]],
                                facecolor=("#e9f1fc", "#e6f3ee")[i], edgecolor="none"))
            ax.plot(*np.array([row["b"+side], row["c"+side]]).T, color="#8c99a5", lw=1.5)
            ax.plot(*np.array([row["a"], row["c"+side]]).T, color=blue, lw=2.7)
        ax.plot(*np.array([row["bl"], row["br"]]).T, color=red, lw=2.7)
        ax.text(high[0]+0.24*width, (row["a"][1]+row["cl"][1])/2,
                f"ROW {i+1}", color=MUTED, fontsize=11, weight="bold", va="center")
    ax.plot(*np.array([second["cl"], second["cr"]]).T, color=red, lw=1.5,
            linestyle=(0, (4, 4)), alpha=0.6)

    def label(point, text, dx=0, dy=0, ha="center", size=14):
        ax.plot(*point, "o", color=INK, ms=4, zorder=5)
        ax.annotate(text, point, xytext=(dx, dy), textcoords="offset points",
                    ha=ha, va="center", fontsize=size, color=INK)

    label(first["bl"], r"$B_{L,1}$", -10, -12, "right")
    label(first["br"], r"$B_{R,1}$", 10, -12, "left")
    label(first["a"], r"$A_1$", 0, -17)
    label(first["cl"], r"$C_{L,1}=B_{L,2}$", -10, 3, "right", 12)
    label(first["cr"], r"$C_{R,1}=B_{R,2}$", 10, 3, "left", 12)
    label(second["a"], r"$A_2$", 0, -17)
    label(second["cl"], r"$C_{L,2}$", -10, 10, "right")
    label(second["cr"], r"$C_{R,2}$", 10, 10, "left")
    if not settings.get("cut_tip", True):
        ax.plot(*outline[:3].T, color="black", lw=1.5)
        label(outline[1], "Tip", 0, -15, size=11)
        low = np.minimum(low, outline[1])

    central, spiral = [], []
    for side in ("l", "r"):
        a, b, c = (first[key] for key in ("a", "b"+side, "c"+side))
        start, end = sorted(np.degrees([np.arctan2(v[1], v[0]) for v in (b-a, c-a)]))
        spiral.append(end-start)
        ax.add_patch(Arc(a, 0.25*width, 0.25*width, theta1=start, theta2=end, color=MUTED))
        middle = np.radians((start+end)/2)
        position = a + 0.30*width*np.array([np.cos(middle), np.sin(middle)])
        ax.text(*position, f"s{side.upper()}={end-start:g}\N{DEGREE SIGN}",
                ha="center", va="center", fontsize=10, color=INK)
        # Central side angles are measured from vertical, not at the short tip.
        tilt = np.degrees(np.arctan2(abs(c[0]-b[0]), c[1]-b[1]))
        central.append(tilt)
    b, c = first["br"], first["cr"]
    reference_height = 0.75*(c[1]-b[1])
    ax.plot([b[0], b[0]], [b[1], b[1]+reference_height], color=MUTED, ls=":", lw=1)
    side_angle = np.degrees(np.arctan2(c[1]-b[1], c[0]-b[0]))
    radius = min(0.15*width, 0.7*reference_height)
    ax.add_patch(Arc(b, 2*radius, 2*radius, theta1=side_angle, theta2=90, color=MUTED))
    middle = np.radians((side_angle+90)/2)
    ax.annotate(f"R={central[1]:g}\N{DEGREE SIGN}",
                b+radius*np.array([np.cos(middle), np.sin(middle)]),
                xytext=b+[0.12*width, 0.4*(c[1]-b[1])],
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.7),
                ha="left", va="center", fontsize=10, color=INK)
    ax.set_aspect("equal")
    ax.set_xlim(low[0]-0.31*width, high[0]+0.47*width)
    ax.set_ylim(low[1]-0.10*width, high[1]+0.12*width)
    ax.axis("off")
    fig.text(0.5, 0.94, "Shell geometry: two stacked rows", ha="center",
             fontsize=23, weight="bold", color=INK)
    fig.text(0.5, 0.88, "A joins the left and right triangles; each row's C vertices become the next row's B vertices.",
             ha="center", fontsize=11.5, color=MUTED)
    fig.text(0.5, 0.82,
             f"Central L/R = {central[0]:g}\N{DEGREE SIGN} / {central[1]:g}\N{DEGREE SIGN}"
             f"     Spirality sL/sR = {spiral[0]:g}\N{DEGREE SIGN} / {spiral[1]:g}\N{DEGREE SIGN}",
             ha="center", fontsize=12, color=INK)
    handles = [Line2D([0], [0], color=red, lw=2.7, label="AB: transverse crease"),
               Line2D([0], [0], color=blue, lw=2.7, label="AC: diagonal crease"),
               Line2D([0], [0], color="#8c99a5", lw=1.5, label="BC: outer side")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.205),
               ncol=3, frameon=False, fontsize=11)
    fig.text(0.5, 0.17, "Triangle angles: at A = s; at B = 90\N{DEGREE SIGN} + L/R; at C = 90\N{DEGREE SIGN} - L/R - s.",
             ha="center", fontsize=11, color=INK)
    fig.text(0.5, 0.105, "central_angle_degrees = L + R; spirality_degrees sets sL and sR.\n"
             "The central angles control side slopes. tip_height controls the short tip.",
             ha="center", fontsize=10.5, color=MUTED, linespacing=1.6)
    fig.text(0.5, 0.055, caption + " | First two rows; curve_scale=1; spacing_multiplier=1.\n"
             "Drawn to scale. Dashed transverse line: following row. Dotted vertical: angle reference.",
             ha="center", fontsize=10, color=MUTED, linespacing=1.6)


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
            "Fuse ammonites  /  Turbinator recipes",
            "elecia_shells",
            load_config(BASE / "patterns/fuse_spirals/ammonite_ca30_sa15.toml")["pattern"]["elecia_shells"] | {"layers": 12},
            'model="turbinator"  curve_scale=1  layers=12  spacing_multiplier=1\n'
            "central_angle_degrees=30  spirality_degrees=15\n"
            'tip_height="auto"  cut_tip=false  tip_crease=false  centerline=false',
            [
                Comparison(
                    "Central angle",
                    "Split equally between left and right; use side-specific settings for asymmetry.",
                    "central_angle_degrees",
                    [15, 30, 45],
                ),
                Comparison(
                    "Spirality angle",
                    "Applied to both sides. Keep central_angle_degrees/2 + spirality_degrees below 90.",
                    "spirality_degrees",
                    [10, 15, 25],
                ),
                Comparison(
                    "Centerline",
                    "Joins the central angle points from tip to wide cut, using cross_color (red by default).",
                    "centerline",
                    [False, True],
                ),
                Comparison(
                    "Spacing multiplier",
                    "Scales row advance; outer crease ends meet the cut outline.",
                    "spacing_multiplier",
                    [0.75, 1, 2],
                ),
            ],
            "Recipes: patterns/fuse_spirals/ammonite*.toml. The diagram below shows two rows of this baseline.\n"
            'tip_height="auto" calculates the short tip from spirality. '
            "Red transverse / blue diagonal colors are defaults.",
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
