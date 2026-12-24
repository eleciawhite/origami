"""Build a four-page Turbinator reference from the actual pattern generator."""

import argparse
from pathlib import Path

from matplotlib.backends.backend_pdf import PdfPages

from build_pattern_cheatsheets import BASE, INK, MUTED, RULE, draw, plt


BASELINE = dict(model="turbinator", central_angle_degrees=30,
                spirality_degrees=15, layers=8, curve_scale=1,
                spacing_multiplier=1, cut_tip=False, tip_height="auto",
                tip_crease=False, centerline=False, kite_layers=0,
                angle_growth=0, half_shell=False)
BASELINE_TEXT = (
    '[pattern.elecia_shells]  model="turbinator"\n'
    'central_angle_degrees=30  spirality_degrees=15  layers=8  curve_scale=1\n'
    'spacing_multiplier=1  cut_tip=false  tip_height="auto"  tip_crease=false\n'
    'centerline=false  kite_layers=0  angle_growth=0  half_shell=false'
)


def page(number, title, subtitle, baseline=True):
    fig = plt.figure(figsize=(12, 16), facecolor="white")
    fig.text(.045, .97, title, fontsize=23, weight="bold", color=INK, va="top")
    fig.text(.045, .933, subtitle, fontsize=10.5, color=MUTED, va="top", linespacing=1.5)
    if baseline:
        fig.text(.045, .886, BASELINE_TEXT, fontsize=9.5, color=INK, va="top",
                 fontfamily="DejaVu Sans Mono", linespacing=1.5)
    fig.text(.045, .026, "Actual generator previews; fitted independently. Compare shape, not absolute size.\n"
             "Red: mountain / blue: valley / green: slit / black: cut. Flat patterns; folded forms are not simulated.",
             fontsize=9, color=MUTED, linespacing=1.5)
    fig.text(.95, .026, f"{number} / 4", fontsize=10, color=INK, ha="right")
    return fig


def preview(fig, rect, changes, omit=()):
    settings = BASELINE | changes
    for key in omit:
        settings.pop(key, None)
    draw(fig.add_axes(rect), {"name": "turbinator_reference",
         "pattern": {"elecia_shells": settings}, "boundary": {"shape": "pattern"}})


def families():
    fig = page(1, "Turbinator / family combinations",
               "Ammonites, symmetric and asymmetric shells, and nautilus half-shells share this model.\n"
               "Each card starts from the baseline below; apply only its listed changes. These are illustrative variants.")
    cards = [
        ("Straight ammonite", "No changes to the baseline.", {},
         "Shared angles give symmetry; the automatic tip follows spirality."),
        ("Curved ammonite + center crease", 'curve_scale=0.95; centerline=true',
         dict(curve_scale=.95, centerline=True),
         "Curvature and a center crease also work on ammonite recipes."),
        ("Symmetric shell + kite end", 'central_angle_degrees=50; spirality_degrees=17\ncurve_scale=0.95; kite_layers=1',
         dict(central_angle_degrees=50, spirality_degrees=17, curve_scale=.95, kite_layers=1),
         "Wider side angles, curved creases, and a pointed end combine."),
        ("Nautilus half-shell", 'central_angle_degrees=50; spirality_degrees=17\ncurve_scale=0.95; kite_layers=1; half_shell=true',
         dict(central_angle_degrees=50, spirality_degrees=17, curve_scale=.95, kite_layers=1, half_shell=True),
         "The symmetric shell at left, cut through its center."),
        ("Spaced nautilus half-shell", 'central_angle_degrees=50; spirality_degrees=17\ncurve_scale=1.1; kite_layers=1; half_shell=true\nspacing_multiplier=1.71; cut_tip=true',
         dict(central_angle_degrees=50, spirality_degrees=17, curve_scale=1.1, kite_layers=1,
              half_shell=True, spacing_multiplier=1.71, cut_tip=True),
         "Spacing, opposite curve bow, and tip truncation combine."),
        ("Asymmetric shell", 'central_left_degrees=0; central_right_degrees=15\nspirality_left_degrees=35; spirality_right_degrees=25\ncurve_scale=0.95; kite_layers=1; cut_tip=true',
         dict(central_left_degrees=0, central_right_degrees=15, spirality_left_degrees=35,
              spirality_right_degrees=25, curve_scale=.95, kite_layers=1, cut_tip=True),
         "Side-specific angles override the shared angles in the baseline."),
    ]
    for i, (title, code, changes, note) in enumerate(cards):
        row, col = divmod(i, 2)
        x, top = .045 + col*.47, .79-row*.22
        fig.text(x, top, title, fontsize=13, weight="bold", color=INK, va="top")
        fig.text(x, top-.025, code, fontsize=8.4, color=INK, va="top",
                 fontfamily="DejaVu Sans Mono", linespacing=1.4)
        preview(fig, (x+.025, top-.182, .39, .105), changes)
        fig.text(x, top-.194, note, fontsize=8.5, color=MUTED, va="top")
    fig.text(.045, .105, "Where the families connect", fontsize=12, color=INK, weight="bold")
    fig.text(.045, .088, 'Conch shares the paired triangles and common controls; model="conch" adds bottom_extension and bottom_pleats.\n'
             "Conch does not accept half_shell, kite_layers, or angle_growth. Whirlpool/Curlpool and Alicorn use other constructions.\n"
             "Starting files: patterns/fuse_spirals/ammonite*.toml and patterns/elecia_shells/*.toml.",
             fontsize=9.5, color=MUTED, va="top", linespacing=1.5)
    return fig


def interactions():
    fig = page(2, "Turbinator / parameter interactions",
               "Read across to vary one control, then down to vary the other. Each cell starts from the baseline.\n"
               "Use these combinations on full shells; half_shell=true also works when the angles remain symmetric.")
    grids = [
        (.785, "Curvature × row spacing", "curve_scale", [.95, 1, 1.1],
         "spacing_multiplier", [1, 1.5, 2],
         "Curvature changes the bow; spacing changes row advance. Outer ends meet the cut. Clearance depends on both."),
        (.415, "Central angle × spirality", "central_angle_degrees", [15, 30, 50],
         "spirality_degrees", [10, 20, 30],
         "Central angle controls the side slopes; spirality controls diagonal slope and row rise. Both affect width growth."),
    ]
    for top, title, xkey, xs, ykey, ys, note in grids:
        fig.text(.045, top, title, fontsize=13, weight="bold", color=INK, va="top")
        fig.text(.23, top-.026, f"Columns: {xkey}", fontsize=10, color=MUTED)
        fig.text(.045, top-.052, f"Rows:\n{ykey}", fontsize=9, color=MUTED, va="top")
        for col, value in enumerate(xs):
            fig.text(.34+col*.245, top-.048, str(value), ha="center", fontsize=11, color=INK)
        for row, yvalue in enumerate(ys):
            y = top-.141-row*.087
            fig.text(.13, y+.036, str(yvalue), ha="center", fontsize=11, color=INK)
            for col, xvalue in enumerate(xs):
                preview(fig, (.235+col*.245, y, .21, .077), {xkey: xvalue, ykey: yvalue})
        fig.text(.045, top-.338, note, fontsize=9, color=MUTED, va="top")
    return fig


def controls():
    fig = page(3, "Turbinator / growth and end treatments",
               "Each row compares changes to the baseline. Labels show all overrides; omitted keys use the model default.\n"
               "These controls can combine with curvature, spacing, and symmetric half-shells.")
    rows = [
        ("Layer count × evolving spirality", "angle_growth multiplies both spirality angles by 1 + angle_growth after each row.", [
            ("layers=4", dict(layers=4), ()), ("layers=16", dict(layers=16), ()),
            ("angle_growth=-0.04", dict(angle_growth=-.04), ()),
            ("angle_growth=0.04", dict(angle_growth=.04), ())]),
        ("Wide-end cut: kite_layers", "The kite anchors at the start of the last k crease layers; it changes the cut and clips those creases.", [
            ("kite_layers=0", dict(kite_layers=0), ()), ("kite_layers=1", dict(kite_layers=1), ()),
            ("kite_layers=3", dict(kite_layers=3), ())]),
        ("Narrow-end cut: cut_tip and tip_height", 'Numeric tip_height is a fraction of initial_width; "auto" derives it from spirality.', [
            ("cut_tip=true", dict(cut_tip=True), ()),
            ("tip_height omitted", {}, ("tip_height",)),
            ('tip_height="auto"', {}, ()), ("tip_height=0.25", dict(tip_height=.25), ())]),
        ("Center treatment × spacing", "All four use spacing_multiplier=1.5. A center crease crosses the gaps; the short slit stops at the first row.", [
            ("tip_crease=false", dict(spacing_multiplier=1.5), ()),
            ("tip_crease=true", dict(spacing_multiplier=1.5, tip_crease=True), ()),
            ("centerline=true", dict(spacing_multiplier=1.5, centerline=True), ()),
            ("half_shell=true", dict(spacing_multiplier=1.5, half_shell=True), ())]),
    ]
    for row, (title, note, variants) in enumerate(rows):
        top = .79-row*.18
        fig.text(.045, top, title, fontsize=13, weight="bold", color=INK, va="top")
        fig.text(.045, top-.022, note, fontsize=9.2, color=MUTED, va="top")
        width = .91/len(variants)
        for col, (label, changes, omit) in enumerate(variants):
            x = .045+col*width
            fig.text(x+width/2, top-.045, label, fontsize=9, color=INK, ha="center",
                     fontfamily="DejaVu Sans Mono")
            preview(fig, (x+.015, top-.16, width-.03, .105), changes, omit)
    return fig


def parameter_index():
    fig = page(4, "Turbinator / complete parameter index",
               "Keys belong in [pattern.elecia_shells]. Defaults here are the model defaults, not the visual baseline.\n"
               'Set model="turbinator" explicitly when copying settings between families.', baseline=False)
    rows = [
        ("model", '"turbinator"', "Selects the paired-triangle shell generator."),
        ("central_angle_degrees", "30", "Split equally between sides unless explicitly overridden."),
        ("central_left_degrees\ncentral_right_degrees", "shared / 2", "Side slopes from vertical. Each: 0 ≤ angle < 90°; sum > 0."),
        ("spirality_degrees", "unset", "Sets the same spirality on both sides when supplied."),
        ("spirality_left_degrees\nspirality_right_degrees", "12 / 15*", "Diagonal angles; explicit sides override shared spirality."),
        ("layers", "15", "Integer 1–1000; one additional geometry pass shapes the end."),
        ("angle_growth", "0", "Each step: s ← s × (1 + growth). Must be greater than −1."),
        ("curve_scale", "1", "Positive. 1: straight; below/above 1 bow in opposite directions."),
        ("spacing_multiplier", "1", "Positive. Below 1 compresses; above 1 separates row baselines."),
        ("half_shell", "false", "Keep the right half. Both pairs of side angles must match."),
        ("kite_layers", "0", "Integer 0–layers. 0: flat wide end; positive: pointed kite cut."),
        ("cut_tip", "true", "Remove the initial tip from the outline."),
        ("tip_height", "omitted", 'Omitted: central-angle tip; "auto": spirality tip; number: width fraction.'),
        ("tip_crease", "true", "Short slit if tip retained; suppressed by centerline or half-shell."),
        ("centerline", "false", "Full-length cross-color crease; requires symmetry; absent on half-shell."),
        ("initial_width", "1", "Positive initial BL–BR span; scales the pattern before output fitting."),
        ("cross_color", '"red"', "Transverse creases and the optional centerline."),
        ("diagonal_color", '"blue"', "Diagonal creases."),
        ("tip_color", '"green"', "Short tip slit, when present."),
    ]
    table = fig.add_axes((.045, .275, .91, .605))
    table.axis("off")
    grid = table.table(cellText=rows, colLabels=["Parameter", "Default", "Meaning / combinations"],
                       colWidths=[.27, .12, .61], cellLoc="left", colLoc="left", bbox=[0, 0, 1, 1])
    grid.auto_set_font_size(False)
    grid.set_fontsize(9)
    for (row, col), cell in grid.get_celld().items():
        cell.set_edgecolor(RULE)
        cell.set_linewidth(.5)
        cell.PAD = .04
        cell.set_text_props(color=INK)
        if row == 0:
            cell.set_facecolor("#e9f1fc")
            cell.set_text_props(weight="bold")
        elif row % 2 == 0:
            cell.set_facecolor("#f7f9fb")
        if col == 0:
            cell.set_text_props(fontfamily="DejaVu Sans Mono", fontsize=8.7)
    notes = [
        (.25, "Angle rules and symmetry", "* Without shared spirality, the left/right defaults are 12°/15°: asymmetric. Set spirality_degrees for symmetry.\n"
         "At every row, including the final outline pass: 0 < spirality_side < 90° − central_side. Growth must preserve this.\n"
         "Shared central angle divides by two; shared spirality does not. Explicit side settings always take precedence."),
        (.175, "Curve shape, tip, and spacing", "Curve handle = (start + end) / (2 × curve_scale), before row translation; this bow depends on the origin.\n"
         "tip_height also sets the seed for row spacing, even when cut_tip=true. In symmetry, auto tip height = width × tan(s) / 2.\n"
         "Rows retain their curves; outer ends extend to the straight cut. Spacing also advances the final outline."),
        (.10, "Size and assignments", 'Use [output] width / height for physical size and [boundary] shape="pattern" for the shell cut.\n'
         "With output fitting, initial_width alone usually changes no final physical dimensions.\n"
         'Color names: red, blue, black, green, yellow, magenta. Color changes alter fold/cut assignments, not shape.'),
    ]
    for y, title, note in notes:
        fig.text(.045, y, title, fontsize=11, weight="bold", color=INK, va="top")
        fig.text(.045, y-.019, note, fontsize=9.4, color=MUTED, va="top", linespacing=1.5)
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=BASE / "docs")
    parser.add_argument("--svg", action="store_true", help="also save vector reference pages")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plt.switch_backend("Agg")
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none",
                         "svg.hashsalt": "creasegen-turbinator"})
    builders = [("families", families), ("interactions", interactions),
                ("controls", controls), ("parameters", parameter_index)]
    with PdfPages(args.output_dir / "turbinator-cheatsheet.pdf",
                  metadata={"Title": "Turbinator parameters and family combinations", "CreationDate": None}) as pdf:
        for name, build in builders:
            fig = build()
            dest = args.output_dir / f"turbinator-{name}-cheatsheet"
            fig.savefig(dest.with_suffix(".png"), dpi=160)
            if args.svg:
                fig.savefig(dest.with_suffix(".svg"), metadata={"Date": None})
            pdf.savefig(fig)
            plt.close(fig)
    print(f"Four Turbinator PNG pages and PDF saved to {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
