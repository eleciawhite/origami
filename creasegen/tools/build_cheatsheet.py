"""Regenerate the README cheatsheets using the current KateTess interpreter."""

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import PathPatch
from matplotlib.path import Path as PlotPath
import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from creasegen_core.geometry import bounds  # noqa: E402
from creasegen_core.generators.kernels import Kernel  # noqa: E402
from creasegen_core.generators.katetess import (  # noqa: E402
    COLORS,
    interpret_line,
    interpret_tess,
)

INK = "#182d40"
MUTED = "#516475"
GUIDE = "#c9d1d9"
KERNEL = Kernel(width=1.0, height=0.4, angle_degrees=180)


def text(ax, x, y, value, size=10, color=INK, **kwargs):
    return ax.text(
        x,
        y,
        value,
        transform=ax.transAxes,
        fontsize=size,
        color=color,
        va="top",
        **kwargs,
    )


def draw(ax, rows, limits=None, endpoints=False, pivot=None):
    """Draw the actual interpreter's line/cubic segments, without sampling."""
    strokes = interpret_tess("cheatsheet", rows, KERNEL, tolerance=1e-5)
    for stroke in strokes:
        vertices, codes, last = [], [], None
        for segment in stroke.segments:
            points = segment.points
            if last is None or np.linalg.norm(last - points[0]) > 1e-8:
                vertices.append(points[0])
                codes.append(PlotPath.MOVETO)
            vertices.extend(points[1:])
            command = PlotPath.LINETO if len(points) == 2 else PlotPath.CURVE4
            codes.extend([command] * (len(points) - 1))
            last = points[-1]
        ax.add_patch(
            PathPatch(
                PlotPath(vertices, codes),
                fill=False,
                color=COLORS[stroke.color],
                lw=2.0,
                zorder=3,
            )
        )
        if endpoints:
            first, last = stroke.segments[0].start, stroke.segments[-1].end
            ax.plot(*first, "o", color=COLORS[stroke.color], ms=5, zorder=4)
            ax.plot(
                *last,
                "o",
                markeredgecolor=COLORS[stroke.color],
                markerfacecolor="white",
                ms=5,
                zorder=4,
            )
    box = bounds(strokes)
    if limits is None:
        low = np.minimum(box[0], (0, 0))
        high = np.maximum(box[1], (KERNEL.width, 0))
        span = np.maximum(high - low, (0.4, 0.4))
        low, high = low - span * 0.09, high + span * 0.09
    else:
        low, high = np.array(limits)
    # Baselines belong to text rows; h/H move the next row's baseline.
    baseline = 0.0
    for row in rows:
        ax.axhline(baseline, color=GUIDE, lw=0.9, ls=(0, (3, 3)), zorder=1)
        _, height, _ = interpret_line(row, KERNEL, 1e-5)
        baseline -= height
    if pivot is not None:
        ax.plot(*pivot, "+", color=INK, ms=10, mew=1.5, zorder=5)
    ax.set_xlim(low[0], high[0])
    ax.set_ylim(low[1], high[1])
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")


def page(title, subtitle, height):
    fig = plt.figure(figsize=(12, height), facecolor="white")
    fig.text(
        0.045,
        0.977,
        title,
        fontsize=24,
        weight="bold",
        color=INK,
        va="top",
    )
    fig.text(
        0.045,
        0.945,
        subtitle,
        fontsize=10.5,
        color=MUTED,
        va="top",
        linespacing=1.6,
    )
    return fig


def card(fig, spec, title, code, note, rows, **drawing):
    panel = fig.add_subplot(spec)
    panel.axis("off")
    text(panel, 0.03, 0.97, title, size=12, weight="bold")
    text(
        panel,
        0.03,
        0.82,
        code,
        size=10.5,
        fontfamily="DejaVu Sans Mono",
        linespacing=1.4,
    )
    text(panel, 0.03, 0.025, note, size=9, color=MUTED)
    plot = panel.inset_axes([0.05, 0.13, 0.9, 0.47])
    draw(plot, rows, **drawing)


def alphabet():
    fig = page(
        "KateTess  /  curve alphabet",
        "Agnesi kernel: width 1, height 0.4, angle 180 degrees. "
        "Changing the kernel changes the curve shape.\n"
        "Dashed gray = row baseline. Filled dot = start; hollow dot = end. "
        "Read each curve from left to right.",
        11.5,
    )
    grid = fig.add_gridspec(
        4,
        4,
        left=0.04,
        right=0.97,
        top=0.88,
        bottom=0.07,
        hspace=0.42,
        wspace=0.18,
        height_ratios=[1, 1, 0.95, 0.95],
    )
    symbols = [
        ("A", "0 to +h to 0"),
        ("a", "-h to 0 to -h"),
        ("U", "0 to -h to 0"),
        ("u", "+h to 0 to +h"),
        ("B", "-h to +h; flat ends"),
        ("b", "+h to -h; flat ends"),
        ("C", "-h to +h; flat middle"),
        ("c", "+h to -h; flat middle"),
    ]
    for i, (symbol, note) in enumerate(symbols):
        panel = fig.add_subplot(grid[i // 4, i % 4])
        panel.axis("off")
        text(panel, 0.03, 0.98, symbol, size=25, weight="bold")
        text(panel, 0.03, 0.08, note, size=9, color=MUTED)
        plot = panel.inset_axes([0.05, 0.18, 0.9, 0.58])
        draw(
            plot,
            [f"red {symbol}"],
            endpoints=True,
            limits=((-0.08, -0.49), (1.08, 0.49)),
        )
    combos = [
        ("Alternating arches", "A U A U", "Returns to baseline at each join."),
        ("Alternating B curves", "B b B b", "A smooth wave with flat peaks."),
        ("Alternating C curves", "C c C c", "Flat midpoints; pointed joins."),
        (
            "The notebook's first row",
            "x a x A x u x U",
            "Each x lifts the pen and advances one width.",
        ),
    ]
    for i, (title, code, note) in enumerate(combos):
        row, col = 2 + i // 2, (i % 2) * 2
        end_col = col + 2
        card(
            fig,
            grid[row, col:end_col],
            title,
            f"red {code}",
            note,
            [f"red {code}"],
        )
    fig.text(
        0.045,
        0.026,
        "h in the curve descriptions means kernel height (0.4 here). "
        "Uppercase/lowercase are distinct. "
        "These shapes are not all sine waves.",
        fontsize=9,
        color=MUTED,
    )
    return fig


def controls():
    fig = page(
        "KateTess  /  from text to geometry",
        "Same Agnesi kernel: width 1, height 0.4. "
        "Each panel has its own scale; overlaid paths share coordinates.\n"
        "Each code line is a separate string in pattern.lines. "
        "Gray dashed lines are guides, not exported folds.",
        17,
    )
    grid = fig.add_gridspec(
        6,
        2,
        left=0.04,
        right=0.97,
        top=0.89,
        bottom=0.10,
        hspace=0.43,
        wspace=0.15,
    )
    examples = [
        (
            "Scale both dimensions",
            ["red A h0", "blue A2"],
            "A2 doubles width and height; red is the original.",
        ),
        (
            "Scale width and height separately",
            ["red A h0", "blue A2,0.5"],
            "Blue: twice the width, half the height.",
        ),
        (
            "Straight lines and diagonals",
            ["red -2 x F1,1 S1,1"],
            "-2 spans 2 widths. F rises; S falls. f/s are aliases.",
        ),
        (
            "Verticals, signs, and a short mark",
            ["red x | x |-1 x |2 x |-2 x *"],
            "| has zero width. * is a vertical mark, height / 20.",
        ),
        (
            "Leave a gap",
            ["red A x A"],
            "x moves right by one width with the pen lifted.",
        ),
        (
            "Move backward",
            ["red A x-1 U"],
            "x-1 moves back one width; U starts beneath A.",
        ),
        (
            "Connectors versus pen-up",
            ["red A B h2.5", "blue A x0 B"],
            "Red gets a vertical connector. x0 suppresses it.",
        ),
        (
            "Move the next row",
            ["red A h1", "blue U H0.8", "red A"],
            "Baselines: 0, -0.4, -1.2. h0 would keep a baseline.",
        ),
        (
            "Phase the whole row",
            ["red A U h0", "blue A U o1"],
            "o1 shifts left by half a base width, then wraps.",
        ),
        (
            "Phase only one motif",
            ["red u x u h0", "blue u@0.5 x u"],
            "@0.5 shifts half this motif's period; the gap stays put.",
        ),
        (
            "Rotate about the origin",
            ["red A U h0", "blue A U r30"],
            "r30 rotates row-so-far counterclockwise; + is (0, 0).",
        ),
        (
            "Rotate about a chosen center",
            ["red A U h0", "blue A U r30,1,0"],
            "rANGLE,X,Y uses this pivot; + is (1, 0).",
        ),
    ]
    for i, (title, rows, note) in enumerate(examples):
        pivot = (0, 0) if i == 10 else (1, 0) if i == 11 else None
        card(
            fig,
            grid[i // 2, i % 2],
            title,
            "\n".join(rows),
            note,
            rows,
            pivot=pivot,
        )
    fig.text(
        0.045,
        0.067,
        "Color applies to the entire row. Red/blue overlays above are "
        "comparisons, not recommended fold assignments.",
        fontsize=9,
        color=MUTED,
    )
    labels = [
        ("red", "mountain"),
        ("blue", "valley"),
        ("black", "boundary / hole"),
        ("green", "cut"),
        ("yellow", "flat guide"),
        ("magenta", "undriven"),
    ]
    for i, (color, label) in enumerate(labels):
        x = 0.045 + i * 0.156
        fig.text(
            x,
            0.042,
            "━━",
            color=COLORS[color],
            fontsize=15,
            bbox=dict(facecolor="#f0f2f4", edgecolor="none", pad=1),
        )
        fig.text(x + 0.029, 0.043, label, fontsize=8.5, color=INK)
    fig.text(
        0.045,
        0.019,
        "Use o before rotation. @phase supports A/a/U/u. "
        "black and blk are aliases. "
        "* draws a short line; color sets assignment.",
        fontsize=9,
        color=MUTED,
    )
    return fig


def main() -> None:
    plt.switch_backend("Agg")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=BASE / "docs")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "svg.fonttype": "none",
            "svg.hashsalt": "katetess-cheatsheet",
        }
    )
    with PdfPages(
        args.output_dir / "text-language-cheatsheet.pdf",
        metadata={"Title": "KateTess text language", "CreationDate": None},
    ) as pdf:
        for name, figure in [
            ("text-language-curves", alphabet()),
            ("text-language-controls", controls()),
        ]:
            figure.savefig(
                args.output_dir / f"{name}.svg",
                metadata={"Date": None},
            )
            figure.savefig(args.output_dir / f"{name}.png", dpi=160)
            pdf.savefig(figure)
            plt.close(figure)
    print(f"Cheatsheets saved to {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
