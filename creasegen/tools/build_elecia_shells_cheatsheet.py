"""Build the Elecia shells reference from the current TOML examples."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Arc, Polygon
import numpy as np

from build_pattern_cheatsheets import BASE, INK, MUTED, draw, footer, heading
from creasegen_core import load_config
from creasegen_core.generators.elecia_shells.turbinator import generate


def recipes_sheet(fig):
    heading(
        fig,
        "Elecia shells  /  model recipes",
        "Use [pattern.elecia_shells] and select model in TOML. "
        "Each drawing comes from the named example.\n"
        "Previews fit independently. Curves are exact Beziers; "
        'black outlines use boundary.shape="pattern".',
        "Files: patterns/elecia_shells/*.toml\n"
        "Set final width/height in [output]; the values below are "
        "excerpts, not complete configurations.",
    )
    nautilus = load_config(BASE / "patterns/elecia_shells/nautilus_halfshell.toml")[
        "pattern"
    ]["elecia_shells"]
    examples = [
        (
            "Symmetric curved shell",
            "planispiral_curved",
            'model="turbinator"; curve_scale=0.95\n'
            "central L/R=25; spirality L/R=17; kite_layers=1",
            "Equal left/right angles retain the symmetric construction.",
        ),
        (
            "Asymmetric shell",
            "turbinate_curved",
            'model="turbinator"; curve_scale=0.95\n'
            "central L/R=0/15; spirality L/R=35/25",
            "Independent angles change growth and coiling geometry.",
        ),
        (
            "Conch with extended bottom",
            "conch_curved",
            'model="conch"; curve_scale=0.975\n'
            "bottom_extension=0.3; bottom_pleats=7",
            "Bottom pleats: red triangle sides with blue bisectors.",
        ),
        (
            "Nautilus half-shell",
            "nautilus_halfshell",
            'model="turbinator"; half_shell=true\n'
            f'row_gap={nautilus.get("row_gap", 0):g}; '
            f'curve_scale={nautilus["curve_scale"]:g}; layers={nautilus["layers"]}',
            "row_gap sets blank strip height as a fraction of AB width.",
        ),
        (
            "Curved whirlpool triangles",
            "curlpool_curved",
            'model="curlpool"; curve_bulge=0.2\n'
            "rotation_degrees=10; spirality_degrees=20",
            "curve_bulge=0 gives straight AB edges; 0.2 bends toward C.",
        ),
        (
            "Alicorn: one cubic per row",
            "alicorn",
            'model="alicorn"; layers=6\nrow_colors=["red", "blue"]',
            "Higher rotation_degrees: more bow.\n"
            "Higher spirality_degrees: wider spacing, faster taper.",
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
            fontsize=8.7,
            color=INK,
            fontfamily="DejaVu Sans Mono",
            va="top",
            linespacing=1.4,
        )
        ax = fig.add_axes((x + 0.015, top - 0.214, 0.415, 0.135))
        draw(ax, load_config(BASE / f"patterns/elecia_shells/{name}.toml"))
        fig.text(x, top - 0.224, note, fontsize=8.5, color=MUTED, va="top")
    footer(
        fig,
        "L/R abbreviates central_left/right_degrees and "
        "spirality_left/right_degrees; use the full keys in TOML.\n"
        "Curlpool/Alicorn colors are starting assignments. "
        "Conch uses red transverse / blue diagonal creases, "
        "not the old side colors.",
    )
    return fig


def turbinator_geometry(fig):
    """Draw two straight construction rows using the example's actual vertices."""
    settings = dict(
        load_config(BASE / "patterns/elecia_shells/turbinate_curved.toml")
        ["pattern"]["elecia_shells"]
    )
    settings.update(curve_scale=1, layers=2, kite_layers=0, cut_tip=True)
    strokes, _, _ = generate(settings)
    origin = strokes[0].segments[0].start.copy()
    rows = []
    for i in range(2):
        base, left, right = [
            stroke.segments[0].points - origin
            for stroke in strokes[3 * i:3 * i + 3]
        ]
        rows.append(dict(bl=base[0], br=base[1], a=left[0],
                         cl=left[1], cr=right[1]))

    red, blue = "#d44343", "#2563b9"
    ax = fig.add_axes((0.04, 0.20, 0.93, 0.59))
    for i, row in enumerate(rows):
        for side in ("l", "r"):
            ax.add_patch(Polygon(
                [row["c" + side], row["a"], row["b" + side]],
                facecolor=("#e9f1fc", "#e6f3ee")[i], edgecolor="none",
            ))
            edge = np.array([row["b" + side], row["c" + side]])
            ax.plot(*edge.T, color="#8c99a5", linewidth=1.5)
            diagonal = np.array([row["a"], row["c" + side]])
            ax.plot(*diagonal.T, color=blue, linewidth=2.7)
        base = np.array([row["bl"], row["br"]])
        ax.plot(*base.T, color=red, linewidth=2.7)
        ax.text(1.34, (row["a"][1] + row["cl"][1]) / 2,
                f"ROW {i + 1}", color=MUTED, fontsize=12,
                fontweight="bold", va="center")

    guide = np.array([rows[1]["cl"], rows[1]["cr"]])
    ax.plot(*guide.T, color=red, linewidth=1.5,
            linestyle=(0, (4, 4)), alpha=0.6)

    def label(point, text, dx=0, dy=0, ha="center", size=16):
        ax.plot(*point, "o", color=INK, markersize=5, zorder=5)
        ax.annotate(text, xy=point, xytext=(dx, dy),
                    textcoords="offset points", ha=ha, va="center",
                    fontsize=size, color=INK)

    first, second = rows
    label(first["bl"], r"$B_{L,1}$", -13, -14, ha="right")
    label(first["br"], r"$B_{R,1}$", 13, -14, ha="left")
    label(first["a"], r"$A_1$", 0, -22)
    label(first["cl"], r"$C_{L,1}=B_{L,2}$", -13, ha="right", size=15)
    label(first["cr"], r"$C_{R,1}=B_{R,2}$", 13, ha="left", size=15)
    label(second["a"], r"$A_2$", 0, -22)
    label(second["cl"], r"$C_{L,2}$", -13, 11, ha="right")
    label(second["cr"], r"$C_{R,2}$", 13, 11, ha="left")

    for side in ("l", "r"):
        a = first["a"]
        vectors = [first[key + side] - a for key in ("b", "c")]
        start, end = sorted(np.degrees(
            [np.arctan2(v[1], v[0]) for v in vectors]
        ))
        ax.add_patch(Arc(a, 0.28, 0.28, theta1=start, theta2=end,
                         color=MUTED, linewidth=1.1))
        middle = np.radians((start + end) / 2)
        position = a + 0.215 * np.array([np.cos(middle), np.sin(middle)])
        ax.text(*position, f"{end - start:g}\N{DEGREE SIGN}",
                color=INK, fontsize=12, ha="center", va="center")

    ax.set_aspect("equal")
    ax.set_xlim(-0.47, 1.66)
    ax.set_ylim(-0.14, 0.77)
    ax.axis("off")
    fig.text(0.5, 0.94, "Turbinator: two stacked rows", ha="center",
             fontsize=25, fontweight="bold", color=INK)
    fig.text(0.5, 0.89,
             "Each row has a left and right CAB triangle sharing A.",
             ha="center", fontsize=14, color=MUTED)
    fig.text(0.5, 0.835,
             r"Old $C_L$ and $C_R$ become new $B_L$ and $B_R$; "
             r"a new $A$ is placed between them.",
             ha="center", fontsize=14, color=INK)
    handles = [
        Line2D([0], [0], color=red, lw=2.7, label="AB: transverse crease"),
        Line2D([0], [0], color=blue, lw=2.7, label="AC: diagonal crease"),
        Line2D([0], [0], color="#8c99a5", lw=1.5, label="BC: outer edge"),
    ]
    fig.legend(handles=handles, loc="lower center",
               bbox_to_anchor=(0.5, 0.135), ncol=3, frameon=False, fontsize=12)
    fig.text(0.5, 0.105, "Dashed red line: baseline of the following row.",
             ha="center", fontsize=11, color=MUTED)
    angle_text = " | ".join(
        f"{name} L/R: {settings[key + '_left_degrees']:g}\N{DEGREE SIGN} / "
        f"{settings[key + '_right_degrees']:g}\N{DEGREE SIGN}"
        for name, key in (("central", "central"), ("spirality", "spirality"))
    )
    fig.text(0.5, 0.062, "turbinate_curved.toml geometry | " + angle_text,
             ha="center", fontsize=11, color=MUTED)
    fig.text(0.5, 0.032,
             "Straight construction shown (curve_scale = 1); drawn to scale.",
             ha="center", fontsize=11, color=MUTED)


def sheet():
    fig = plt.figure(figsize=(12, 22.5), facecolor="white")
    recipes, geometry = fig.subfigures(2, 1, height_ratios=(14.5, 8), hspace=0)
    recipes_sheet(recipes)
    turbinator_geometry(geometry)
    return fig


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=BASE / "docs")
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--svg", action="store_true")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plt.switch_backend("Agg")
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
    fig = sheet()
    dest = args.output_dir / "elecia-shells-cheatsheet"
    fig.savefig(dest.with_suffix(".png"), dpi=160)
    if args.pdf:
        fig.savefig(dest.with_suffix(".pdf"), metadata={"CreationDate": None})
    if args.svg:
        fig.savefig(dest.with_suffix(".svg"), metadata={"Date": None})
    plt.close(fig)
    print(dest.with_suffix(".png"))


if __name__ == "__main__":
    main()
