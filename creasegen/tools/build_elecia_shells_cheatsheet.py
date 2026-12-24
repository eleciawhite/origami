"""Build the Elecia shells reference from the current TOML examples."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

from build_pattern_cheatsheets import BASE, INK, MUTED, draw, footer, heading, shell_geometry
from creasegen_core import load_config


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
            f'spacing_multiplier={nautilus.get("spacing_multiplier", 1):g}; '
            f'curve_scale={nautilus["curve_scale"]:g}; layers={nautilus["layers"]}',
            "spacing_multiplier scales the vertical distance between rows.",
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
        "Conch uses red transverse / blue diagonal creases.",
    )
    return fig


def sheet():
    fig = plt.figure(figsize=(12, 22.5), facecolor="white")
    recipes, geometry = fig.subfigures(2, 1, height_ratios=(14.5, 8), hspace=0)
    recipes_sheet(recipes)
    settings = load_config(BASE / "patterns/elecia_shells/turbinate_curved.toml")["pattern"]["elecia_shells"]
    shell_geometry(geometry, settings, "turbinate_curved.toml")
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
