# CreaseGen

Generate origami crease patterns from TOML for Cricut scoring and Amanda Ghassaei's [Origami
Simulator](https://origamisimulator.org/). CreaseGen supports Etakerina Lukashva curves, Robert Lang tilings, and Yoshimura sine patterns, plus Tomoko Fuse whirlpools and ammonites, through shared sizing, clipping, and SVG export. SVG geometry uses straight segments and cubic Bezier paths.

`creasegen.py` is the local command-line entry point. Patterns and kernel settings
live in TOML files. The original Colab notebooks remain in [LukashevaCurved](../LukashevaCurved/), [FuseSpirals](../FuseSpirals/), and [LangTiling](../LangTiling/) as historical references. This code was generated from those with help from Codex.

The KateTess pattern family is based on
[Curved Origami: Unlocking the Secrets of Curved Folding in Easy Steps](https://www.amazon.com/Curved-Origami-Unlocking-Secrets-Folding/dp/0997311991)
by Ekaterina Lukasheva. KateTess reproduces patterns from the book and extends
the A, B, and C curve definitions to build different tessellations.

## Quick start

```powershell
cd "C:\Users\eleci\personal projects\origami\git\creasegen"
python creasegen.py patterns/katetess/waves.toml --preview
python creasegen.py patterns/katetess/pretty22.toml --preview
python creasegen.py patterns/katetess/flower3.toml --preview
python creasegen.py patterns/lang_tiling/miura_shift.toml --preview
python creasegen.py patterns/yoshi_sines/acorns.toml --preview
python creasegen.py patterns/fuse_spirals/whirlpool_square.toml --preview
python creasegen.py patterns/fuse_spirals/ammonite_spaced.toml --preview
```

The example configurations write to `creasegen/output/<family>/`, with separate
`katetess`, `lang_tiling`, `yoshi_sines`, and `fuse_spirals` directories:

- `NAME_simulator.svg`: ungrouped paths, assignment colors, fold-angle opacity.
- `NAME_cricut.svg`: paths grouped by assignment, full opacity, no yellow guides.
- `NAME_preview.png`: optional preview of the same Beziers, with size in mm.

No installation is needed in the reviewed local Python environment. Python 3.11+
and NumPy are required. Matplotlib is optional, for `--preview` only.

```powershell
python creasegen.py patterns/katetess/waves.toml --check
python creasegen.py patterns/katetess/waves.toml --check --expanded
python creasegen.py patterns/katetess/waves.toml --target simulator
python creasegen.py patterns/katetess/waves.toml --output-dir "C:\Users\eleci\personal projects\origami\exports"
python -m pytest tests -q
```

`--check` builds and validates without writing. `--expanded` prints the generated
text rows. `output.directory` is relative to the TOML file; `--output-dir` is
relative to your current directory. Existing output files with the same name are
replaced. Each example is independent. KateTess and Lang examples include their
kernel settings; Yoshimura sine examples use their own analytic settings.

## Visual cheatsheets

These sheets pair actual generated geometry with the inputs that produce it.
The parameter sheets state a baseline and change one setting at a time, with
any extra changes called out. Previews fit independently; use `[output]` for
physical dimensions. Labels and notes are reference annotations, not cut paths.

| Family | PNG reference sheets |
| --- | --- |
| KateTess | [Curve alphabet](docs/kate-curves-cheatsheet.png), [text controls](docs/text-language-controls.png) |
| Lang tilings | [Text recipes](docs/lang-tiling-cheatsheet.png) |
| Yoshimura sines | [Wave controls](docs/yoshi-wave-cheatsheet.png), [rows, phase and crop](docs/yoshi-layout-cheatsheet.png) |
| Fuse whirlpools | [Triangle rows](docs/whirlpool-cheatsheet.png) |
| Fuse ammonites | [Growth and spacing](docs/ammonite-cheatsheet.png) |

[Print the five new sheets as one PDF](docs/pattern-families-cheatsheets.pdf).
The artwork uses the current geometry, clipping, and export colors. Lang's
notebook assignments and the provisional whirlpool assignments are labeled
accordingly; the sheets do not establish foldability.

Regenerate the five new PNG sheets and PDF using the existing Matplotlib install:

```powershell
python tools/build_pattern_cheatsheets.py
```

Add `--svg` for vector reference sheets, or `--output-dir PATH` to save elsewhere.
This does not regenerate the KateTess sheets or change any pattern TOML files.

## Configuration

Copy `patterns/katetess/waves.toml`, change its name, and edit the copy. TOML supports
comments beginning with `#`. Unknown settings/tokens are errors, not ignored typos.

```toml
name = "my_pattern"

[kernel]
type = "agnesi"
width = 1.0
height = 0.4
angle_degrees = 180.0

[output]
width = "12in"
height = "12in"
tolerance = "0.05mm"
stroke_width = "0.2mm"
directory = "../../output/katetess"
target = "both"
fold_angle = 180.0

[boundary]
enabled = true

[pattern]
lines = [
  "red A U A U h1",
  "blue A U A U h1",
]
```

### Kernels

Kernel dimensions are abstract pattern units. A complete A/B/C/U motif has the
specified width. Kernel height is the half-curve height and default row-spacing unit.

| Kernel | Settings | Meaning |
| --- | --- | --- |
| `agnesi` (default) | `width`, `height`, `angle_degrees` | Normalized Agnesi half-curve; larger angles broaden the bell |
| `gaussian` | `width`, `height`, `sigma` | Normalized Gaussian; sigma is approximately old std/N |
| `bezier` | `width`, `height`, `control_points` | One exact cubic half-kernel defined in TOML |

`angle_degrees` retains the notebook's Agnesi shape parameter and its conversion
to radians. It is **not** a paper-fold angle or rotation. Its default is 180.
`output.fold_angle` controls simulator fold targets instead.

Agnesi includes the true half-width endpoint. The migrated N=200 examples use
`width=0.99`, matching their old actual motif width and shape. New patterns should
normally use 1.0. There is no N setting: sampling no longer changes dimensions.

For a custom half-kernel:

```toml
[kernel]
type = "bezier"
width = 1.0
height = 0.4
control_points = [[0.0, 0.0], [0.3, 0.0], [0.7, 1.0], [1.0, 1.0]]
```

These are the start, two handles, and end, normalized to a unit square. Endpoints
must be [0,0] and [1,1], handle x-coordinates must be nondecreasing, and all
coordinates must lie in the square. Tangents are your choice. Selecting/tuning
these kernels needs no Python edits; adding another analytic family does.
The notebook's bump and spiral kernels are deferred from this first version.

### Size and clipping

- Lengths accept `"12in"`, `"30cm"`, `"304.8mm"`, or a number in mm.
- `output.width` and `output.height` are maximum design extents **before clipping**.
  With both specified, uniform scaling fits the pattern inside that box. With one,
  the other follows the aspect ratio. With neither, the design fits within 12 by
  12 inches. Geometry is never stretched to fit.
- By default the black rectangle follows the design bounds. Fuse examples
  explicitly use `boundary.shape="pattern"` for their original cut outlines;
  see [Fuse spirals](#fuse-whirlpools-and-ammonites).
- Set `boundary.width` and `boundary.height` for a particular paper size. The
  design is centered on it. Smaller boundaries crop; larger ones add blank paper.
  These settings do not rescale the design. See `clipped_waves.toml`.
- `boundary.margin` adds space for unspecified boundary dimensions. Explicit
  width/height take precedence over the margin.
- `boundary.enabled=false` omits the outline **and disables clipping**. Do not
  supply other boundary settings when disabled.
- Tolerance defaults to 0.05 mm at final size. It is a geometric approximation
  tolerance, not a guarantee of the Cricut's physical accuracy.

The analytic fitter uses piecewise cubic Hermite curves, represented as Bezier
controls. It bounds each piece's error using a fourth-derivative bound and refines
until it meets physical tolerance. Half the budget is reserved for final sizing
and serialization. Motif height scaling and final physical scale are included;
rotations/translations preserve the error bound. Custom Bezier kernels are exact.
Clipping solves boundary intersections and splits with de Casteljau's algorithm;
it does not flatten the curves or rely on SVG clipping masks.

### Text language

KateTess is the name of this text language and its original pattern family.
Tokens are separated by spaces. Like the notebook, symbols are anchored to the
row baseline: appending advances x, not the baseline y. Differing consecutive
endpoint heights get a straight connector. An `x` gap prevents that connector.
Positive h/H moves subsequent rows down; negative spacing moves them up.

The visual cheatsheets below use the current interpreter with the default
Agnesi kernel (width 1, height 0.4, angle 180 degrees). They build on the
notebook's `symbology_overviewA`; changing the kernel changes the curve shapes.
Filled dots mark starts, hollow dots mark ends, and dashed gray lines show
baselines. The individual symbol panels share a scale.

![KateTess curve alphabet: A, a, U, u, B, b, C, c and their combinations](docs/kate-curves-cheatsheet.png)

[Curve sheet PNG](docs/kate-curves-cheatsheet.png) ·
[Controls sheet PNG](docs/text-language-controls.png)

| Token | Meaning |
| --- | --- |
| `A a B b C c U u` | Original curve families/orientations |
| `A2` | Scale width and height by 2 |
| `A2,0.5` | Scale width by 2 and height by 0.5 |
| `-2` | Horizontal line, two motif widths |
| `\|3` | Vertical line, three kernel heights |
| `x2` / `x-1` | Pen-up movement in motif-width units, including backward movement |
| `F2,3` / `S2,3` | Rising/falling diagonal, two motif widths by three kernel heights |
| `f` / `s` | Aliases for F/S, with identical multiplier behavior |
| `*` | Short vertical segment of kernel.height/20; color controls assignment |
| `h2` / `h0` | Next-row spacing: two kernel heights / same baseline |
| `H0.5` | Next-row spacing in absolute pattern units |
| `r30` | Rotate all geometry constructed so far in the row about the origin |
| `r30,0.5,1.2` | Rotate row-so-far about this center |
| `o1` | Shift left by half a kernel width, wrapping within row width |
| `u@0.5` | Shift this individual periodic motif by half its own period |
| `red blue black blk green yellow magenta` | Whole-row assignment colors |

![KateTess text inputs and outputs: scaling, straight lines, gaps, connectors, row spacing, phase and rotation](docs/text-language-controls.png)

Each displayed code line is a separate string in `pattern.lines`. The controls
sheet uses a separate scale per panel; red/blue overlays show comparisons in
the same coordinates. Its labels and gray guides are reference annotations,
not part of an exported crease pattern.

To try the notebook-style sampler yourself:

```powershell
python creasegen.py patterns/katetess/symbology_overview.toml --preview
```

Edit its kernel or text rows to explore the results. It is a symbol sampler,
not a design intended to fold. To regenerate the labeled SVG, PNG and PDF
cheatsheets after interpreter changes (requires Matplotlib):

```powershell
python tools/build_cheatsheet.py
```

`o` translates and wraps geometry, including gaps. It needs a forward-moving row.
Place o before the first r to phase a row before rotating it (for example,
`red A o1 r30`). A radial operation can likewise rotate a motif containing o.
Placing a nonzero o after rotation is rejected.
Negative phase wraps the other way. o1 always means half the base kernel width,
including on scaled motifs. The old sample-based o implicitly changed distance
when motifs were scaled and rolled gaps inconsistently.

Local @phase is a **fraction of the scaled motif's full period**: A2@0.5 moves
the two-unit-wide motif by one unit. It works on A/a/U/u and keeps surrounding
gaps fixed. Pretty22's four phase rows use u@0.5 and a@0.5. These preserve the
intended curves while removing small missing-point artifacts from rolling NaNs.

### Repetition without Python loops

`pattern.lines` runs first, followed by operations in file order. All share the
same row-spacing cursor. Omit lines if operations generate the whole pattern.
Use repeat operations for headers/footers or blocks of different rows.

```toml
[[pattern.operations]]
kind = "rows"
motif = "b2,0.2 B2,0.2"
repeats = 4            # Copies per row
count = 25            # Rows
colors = ["red", "blue"]
spacing = 0.2         # Kernel heights
phase = 0.0           # Same units as o
phase_step = 1.0
phase_every = 2       # Advance after each pair of rows
prefix = ""           # Optional tokens before the repeated motif
suffix = ""           # Optional tokens after it
```

```toml
[[pattern.operations]]
kind = "repeat"
count = 4
lines = ["red A A A h1", "blue U U U h2"]
```

### Radial and cumulative rotation

```toml
[[pattern.operations]]
kind = "radial"
motif = "A"
repeats = 8
center = "auto"       # Or [0.5, 1.2] in pattern units
start_angle = 0.0
sweep = 360.0
color = "red"
splits = 0.0          # Optional notebook-style straight segments
splits_color = "red"
```

Copies occur at start_angle + i*sweep/repeats, for i from 0 to repeats-1. The
sweep endpoint is not duplicated. Automatic centers join motif endpoints in a
regular circular arrangement. They need distinct endpoints, at least three
repeats, and a full 360-degree sweep; they do not guarantee foldability. Explicit
centers work for open arrangements and motifs intended to remain separate.

`splits` follows the old helper: it adds |splits, rotates it by minus half a repeat
angle about the origin, then around the chosen center. Zero omits the extra lines.

```toml
[[pattern.operations]]
kind = "rotate_snip"
motif = "A U A"
angle = 30.0
sweep = 360.0
advance = -2.6
color = "red"
```

This expands to repeated `motif rANGLE xADVANCE`. Each rotation moves everything
already drawn in the row; it is not independent rotated copies. Advance is in
base motif-width units, corresponding to the old cr. If omitted, the actual
motif terminal x and cos(angle) determine it, without rounding or counting letters.
To keep an old arrangement, explicitly supply its old rounded cr.

### Lang tiling recipes

These examples use the KateTess text interpreter with unit kernel width and
height. The numeric diagonal rise controls the angle; there is no separate
Lang angle setting. Text snippets on the sheet are rounded excerpts. Open the
named file in `patterns/lang_tiling/` for its complete rows and dividers.

![Lang tiling inputs and outputs: Miura angles, Yoshimura, Huffman, changing slopes and chicken wire](docs/lang-tiling-cheatsheet.png)

### Yoshimura sine settings

The examples from both LangTiling notebooks are now local TOML configurations:

- [patterns/lang_tiling/](patterns/lang_tiling/): 10 straight tilings using the
  existing text language and repeat operations.
- [patterns/yoshi_sines/](patterns/yoshi_sines/): 10 sine/straight Yoshimura
  variants using the analytic generator below.
- [Migration catalog](../LangTiling/README.md): every example's notebook source,
  parameter changes, and corrections to the old experimental code.

The wave sheet compares amplitude, frequency, diagonal angle, and normalization.
The layout sheet compares row count, phase progression, taper, and clipping.
Each uses its own stated baseline; start from that baseline to reproduce a panel.

![Yoshimura sine wave controls and their generated curves](docs/yoshi-wave-cheatsheet.png)

![Yoshimura row count, progressive phase, changing lengths and clipping](docs/yoshi-layout-cheatsheet.png)

The subdirectory examples write to `output/lang_tiling/` and
`output/yoshi_sines/`. The notebooks are historical references and are not
required to generate these patterns or run their regression tests.

```toml
name = "my_yoshi"

[output]
width = "12in"
height = "12in"
tolerance = "0.05mm"

[boundary]
enabled = true

[pattern.yoshimura_sines]
length = 6.283185307179586  # 2*pi, in pattern units
rows = 4
frequency = 1.0            # radians per pattern unit
angle_degrees = 35.5
amplitude = 0.25
normalize = true
crop_to_last_row = true
```

This is a complete alternative to `pattern.lines`/`pattern.operations`.
Do not combine it with either of those or with a `[kernel]` table: these are
true sine functions, independent of the Agnesi/Gaussian kernels. All usual
output sizing, tolerance, fold-angle opacity, and boundary settings still apply.
Sines are fitted to cubic Beziers with a fourth-derivative error bound; zero
amplitude or frequency gives exact straight lines.

| Setting | Default | Meaning |
| --- | --- | --- |
| length | 2*pi | Base horizontal span in pattern units |
| rows | 1 | Number of sets, each with two horizontal and two diagonal curves |
| frequency | 1 | Angular frequency in radians per unit; cycles = frequency*length/(2*pi) |
| amplitude | 0.25 | Signed sine amplitude in pattern units; zero gives straight lines |
| angle_degrees | 30 | Diagonal rotation angle, strictly between 0 and 90 |
| normalize | true | Retain the notebook formula: diagonal frequency = frequency/cos(angle) |
| length_step | 0 | Row i has length + (rows-i)*length_step, with i starting at zero |
| start | 0 | Initial x parameter for the sine functions |
| start_step | 0 | Add this to start for each successive row |
| starts | omitted | Explicit array of starts, one per row; replaces start/start_step |
| align_starts | false | Move each row's x origin to zero while preserving its sine phase |
| crop_to_last_row | false | Clip all curves to the last row's horizontal x interval |
| horizontal_color | red | Assignment for the horizontal pair |
| diagonal_color | blue | Assignment for both rotated diagonals |

Each diagonal's unrotated length is the row length divided by cos(angle);
rotation is about its first point. The horizontal pair is separated by
row_length*tan(angle)/2. Successive sets advance vertically by
row_length*tan(angle). These formulas retain the notebook's construction.
In particular, normalize follows the old frequency multiplier; it does not
mean equal cycle counts on horizontal and diagonal curves.

For a continuous phase progression, set `align_starts=true` and change
`start_step`. A horizontal curve's phase is frequency*start radians, and the
diagonal uses its own frequency. The saved random example uses an explicit
`starts` array for reproducibility. `--expanded` reports a comment for each
generated set's start, length and vertical offset instead of text-language rows.

The new black boundary encloses the design by default. The notebook's x-limit
crop becomes actual geometric clipping before physical sizing; disable
`crop_to_last_row` to keep the full curves. This is separate from the final
paper boundary and its clipping. These new examples have geometry/export
regressions, but have not been verified for simulator mesh continuity or
physical folding.

### Fuse whirlpools and ammonites

[patterns/fuse_spirals/](patterns/fuse_spirals/) contains seven configurations
migrated from `FuseSpirals/whirlpool.py` and `FuseSpirals/ammonite.py`. This includes
the ammonite spacing extension (`distmult`). The asymmetric and curved Turbinator
shells remain in `shells/` and are not included in this migration.

```powershell
python creasegen.py patterns/fuse_spirals/whirlpool_square.toml --preview
python creasegen.py patterns/fuse_spirals/ammonite_spaced.toml --preview
```

The whirlpool sheet compares polygon sides, rotation, spirality, and layer count.
The ammonite sheet compares central angle, spirality, layer count, and the spacing
extension. Both use the original shaped cut outlines.

![Fuse whirlpool inputs and outputs: side count, rotation, spirality and layers](docs/whirlpool-cheatsheet.png)

![Fuse ammonite inputs and outputs: central angle, spirality, layers and spacing multiplier](docs/ammonite-cheatsheet.png)

These configurations write to `output/fuse_spirals/`. No libraries were added.
Both migrated scripts' active constructions use straight creases. Their SVGs
use exact `L` segments, without the old sampled points, colored triangle fills,
or plotting margins. The ammonite script's straight quadratic curves have
exactly the same locus as the new lines; no curve approximation is needed.

Each generator table is an alternative to the KateTess text language and the
Yoshimura sine table. Do not mix generators or supply a `[kernel]` table.
`--expanded` prints layer descriptions instead of text-language tokens.

```toml
name = "my_ammonite"

[output]
width = "12in"
height = "12in"
directory = "../../output/fuse_spirals"

[boundary]
enabled = true
shape = "pattern"

[pattern.ammonite]
central_angle_degrees = 30
spirality_degrees = 15
initial_length = 1.0
layers = 20
spacing_multiplier = 1.0
cross_color = "red"
diagonal_color = "blue"
```

| Ammonite setting | Old parameter | Default / meaning |
| --- | --- | --- |
| `central_angle_degrees` | `ca` | 30; central angle |
| `spirality_degrees` | `sa` | 15; spirality angle |
| `initial_length` | `u` | 1; starting half-width in pattern units |
| `layers` | `N` | 20; number of crease layers |
| `spacing_multiplier` | `distmult` | 1; advance multiplier along the centerline, with the original outer-point adjustment |
| `cross_color` | red plots | `red`; mirrored transverse creases |
| `diagonal_color` | blue plots | `blue`; mirrored diagonal creases |

Angles must be positive and `central_angle_degrees/2 + spirality_degrees < 90`.
Spacing and initial length must be positive. Physical size comes from `[output]`;
changing the initial length alone does not change a uniformly fitted design.
Spacing values other than 1 retain the original shifted transverse endpoints;
some of those creases can end inside the paper rather than at the outline.

For a whirlpool, replace the generator table with:

```toml
[pattern.whirlpool]
polygon_sides = 4
rotation_degrees = 20
spirality_degrees = 40
layers = 8
initial_length = 10.0
cross_color = "red"
diagonal_color = "blue"
# angle_offsets_degrees = [0, 20, 40, 60]
```

| Whirlpool setting | Old parameter | Default / meaning |
| --- | --- | --- |
| `polygon_sides` | `polygon_sides` | 4; triangles per layer (3 to 64) |
| `rotation_degrees` | `rotation_rho` | 20; rotation step and triangle-angle input |
| `spirality_degrees` | `spirality_sigma` | 40; triangle's A angle |
| `layers` | `N` | 8; number of triangle rows |
| `initial_length` | hard-coded `ac_len` | 10; starting AC edge in pattern units |
| `angle_offsets_degrees` | `angle_offsets` | Optional list of one angle per side; defaults to `i*rotation_degrees` |
| `cross_color` | unassigned | `red`; triangle AC edges |
| `diagonal_color` | unassigned | `blue`; triangle AB and BC edges |

The basic triangle has beta = 180/polygon_sides + rotation_degrees/2 and
gamma = 180 - spirality_degrees - beta. All three angles must be positive.
The old custom-offset branch referenced an uninitialized variable; the new
implementation uses the supplied list as the initial offsets for every layer's
update. Custom arrangements still need visual inspection.

**Whirlpool fold assignments are starting values for you to check.** The original
SVG had colored triangle faces and black edges, not mountain/valley assignments.
Change the two colors in TOML to reverse the assignment or use `magenta` for
unassigned creases. The ammonite red/blue assignments are preserved.

With `boundary.shape="pattern"`, the original cut polygon is black and closed,
and creases are geometrically clipped to it. Coincident scores along cut edges
are omitted. This keeps the outline as the only cut path. There is no extra
rectangular cut boundary. Do not combine this shape with boundary width, height,
or margin; use output width/height to size it. To use the existing rectangle
behavior, set `shape="rectangle"` (or omit shape). To omit all outlines and
clipping, use only `enabled=false` in `[boundary]`.

The whirlpool retains the implemented truncated tip and standard bottom.
The original `glue_tab` option did nothing, the uncut-tip branch was unfinished,
and the bottom callback had no implementation. Those options are not exposed.
Unknown settings produce errors.

| Example | Source / parameters |
| --- | --- |
| `whirlpool_square.toml` | Saved whirlpool: 4 sides, rho 20, sigma 40, 8 layers |
| `whirlpool_triangle.toml` | Original function defaults: 3 sides, rho 10, sigma 20, 10 layers |
| `whirlpool_pentagon.toml` | Five-sided variation of the default construction |
| `ammonite_ca30_sa15.toml` | First active ammonite call: ca 30, sa 15, 20 layers |
| `ammonite_ca30_sa12.toml` | Parameters named by the saved ca30/sa12 SVG |
| `ammonite_ca30_sa10.toml` | Second active ammonite call: ca 30, sa 10, 20 layers |
| `ammonite_spaced.toml` | Spacing extension: ca 30, sa 15, 12 layers, spacing 2 |

The old `fg28_ca45_sa15_N12_dist2.svg` name says 45, but its source call used
`ca=30`. The migrated example preserves that actual call. Regression fixtures
compare all seven examples to the original scripts, including their outlines.
Tests also cover clipping, sizing, colors, and both SVG profiles. These new
exports have not yet been checked for simulator mesh continuity or physically
folded. The straight-only SVGs do not require curved-crease discretization.

## Examples and migration

The following examples live in `patterns/katetess/`.

| File | Purpose |
| --- | --- |
| waves.toml | Starting point for kernel-generated waves |
| symbology_overview.toml | Notebook-style symbol sampler for learning the text language |
| pretty22.toml | Reference pattern with local phase preserving its shape |
| generic_organic.toml | Repeated rows, slits, converted diagonal multipliers |
| rolling_wave.toml | Alternating phased rows |
| flower3.toml | Two radial motifs with an explicit common center |
| starfish1.toml | Curved and straight radial motifs |
| shrinking_sine.toml | Cumulative rotate_snip construction |
| m_ex27c2.toml | The notebook's previously simulator-tested reference pattern |
| gaussian_flower.toml | Gaussian kernel and automatic radial center |
| custom_bezier.toml | Kernel control points in TOML |
| clipped_waves.toml | 14-inch design cropped to a 12-inch square |

Old f/s used different dimensions from F/S and ignored kernel.height. They now
alias F/S. generic_organic has converted multipliers preserving the old diagonal
dimensions. Its old o2.75 on 2x-wide motifs becomes o5.5. The design remains similar;
old phase/gap artifacts are removed.

Saved notebook plots have no execution counts; later cells reuse a mutable kernel.
Examples use explicit settings from the preceding source definitions. In
particular, ShrinkingSine uses height 0.99 from that sequence; reduce it to 0.4 or
0.2 for gentler arms closer to its saved thumbnail. Saved images cannot establish
which kernel was active when they were made. Future runs are reproducible from TOML.

Starfish's rainbow included black internal geometry. Here all internal paths are
red mountains, rather than treating diagnostic colors as boundary cuts. Adjust
the two operations' colors for your intended fold/cut assignments. Examples show
geometry; not all have been successfully simulated or physically folded.

## Simulator and Cricut

The local `origami/AmandaOrigamiSimulator/js/curvedFolding.js` accepts absolute
cubic C commands and these assignments:

| Stroke | Meaning |
| --- | --- |
| #ff0000 red | Mountain |
| #0000ff blue | Valley |
| #000000 black | Paper boundary / holes |
| #00ff00 green | Slit / cut |
| #ffff00 yellow | Flat triangulation guide |
| #ff00ff magenta | Undriven crease |

Import the simulator SVG with **crease pattern contains curves** selected. Paths
have explicit fill, stroke, and opacity, with no transforms, groups, or clipping
masks. output.fold_angle (0–180) sets mountain/valley opacity; color sets the sign.
The simulator discretizes curves internally. This exporter does not generate a
mesh, repair arbitrary crossings, or guarantee physical foldability.

**Verified pretty22 import settings (local simulator, 2026-12-14):** vertex merge
tolerance **0.01**, curves enabled, discretization interval **1**, curve
approximation tolerance **0.001**. These work for both export profiles. Using a
merge tolerance of 1 instead reproduces missing paper and a disconnected mesh.
The importer uses path coordinates despite the UI's px labels; in these SVGs,
one coordinate unit is 1 mm. See the simulator's
[local setup and regression notes](../../AmandaOrigamiSimulator/LOCAL_DEVELOPMENT.md).

For the Cricut Maker, upload the Cricut SVG to Design Space. Set red and blue
groups to **Score**, then **Attach** them to the cut boundary to keep alignment.
Green and black are cut geometry. Set magenta to Score if used; yellow guides
are omitted. Colors/group names do not automatically choose a tool. Check the
imported dimensions before making the project.

Exact/reversed duplicate segments are removed. Conflicting coincident assignments
produce a note. Partial overlaps and arbitrary crossings are not automatically
resolved; inspect the preview and simulation.

Official references:

- [Simulator import guidance](https://origamisimulator.org/)
- [Cricut operations](https://help.cricut.com/hc/en-us/articles/26922998476183-Design-Space-Selecting-Operation)
- [Cricut Attach](https://help.cricut.com/hc/en-us/articles/360009380514-How-to-use-Attach-in-Design-Space)

## Validation and code layout

Tests cover approximation error after scaling/rotation, cubic clipping, phase,
radial closure, cumulative rotation, duplicates, SVG structure/colors/opacity,
all bundled TOMLs, CLI paths/errors, and pretty22 against original-notebook
geometry. Lang tiling and Yoshi sine tests compare against independent original
notebook samples and check the corrected phase behavior. Pytest is already
available locally. The local simulator has now also
been exercised in a browser with both pretty22 SVGs, including checks of imported
mesh connectivity and area. Desktop Cricut imports and successful interactive
folding still need manual validation.

```text
creasegen/
  creasegen.py                 Command-line entry point
  creasegen_core/
    geometry.py                Shared line/Bezier geometry and clipping
    project.py                 TOML loading, generator selection, sizing
    export.py                  SVG profiles and previews
    polygon.py                 Exact clipping to shaped cut outlines
    validation.py              Shared settings validation and colors
    generators/
      katetess.py              Text interpreter and pattern operations
      kernels.py               KateTess kernel definitions
      yoshi.py                 Analytic Yoshimura sine generator
      fuse.py                  Fuse whirlpools and ammonites
  patterns/
    katetess/                  Original curved-pattern examples
    lang_tiling/               Straight tilings using the text interpreter
    yoshi_sines/               Analytic sine-pattern examples
    fuse_spirals/              Whirlpools and ammonites with shaped outlines
  docs/                        KateTess visual cheatsheets
  tools/                       Cheatsheet builder
  tests/                       Geometry, export, and CLI regressions
  output/                      Generated files, grouped by pattern family
```

`creasegen_core.generators.katetess.interpret_tess(name, pattern, kernel)`
returns geometry without plotting, writing, or downloading files. All generators
use the same geometry and export pipeline. Original Fuse scripts remain in
`../FuseSpirals/` as references.

### Renaming from the local KateTess application

- Run `creasegen/creasegen.py` instead of `LukashevaCurved/katetess.py`.
- Original example TOMLs moved from `patterns/` to `patterns/katetess/`.
  Lang and Yoshi examples retain their family subdirectories.
- Example output directories now resolve to `creasegen/output/<family>/`.
  `output.directory` is still relative to the TOML file, so adjust that setting
  when moving your own configuration files.
- Python imports now use `creasegen_core`; the text interpreter, kernels, and
  Yoshi generator live under `creasegen_core.generators`.
- The pattern language, kernel settings, and generated geometry are unchanged.
  SVG description metadata now names CreaseGen. KateTess remains the language
  and cheatsheet name; the original notebooks stay in `LukashevaCurved/`.

## Reference data provenance

Historical implementation notes are collected here. Pattern files, code comments,
and cheatsheets describe the current settings and behavior.

### Pattern sources and parameter conversions

| Pattern | Source |
| --- | --- |
| `patterns/fuse_spirals/ammonite_ca30_sa10.toml` | FuseSpirals/ammonite.py |
| `patterns/fuse_spirals/ammonite_ca30_sa12.toml` | FuseSpirals/ammonite.py |
| `patterns/fuse_spirals/ammonite_ca30_sa15.toml` | FuseSpirals/ammonite.py |
| `patterns/fuse_spirals/ammonite_spaced.toml` | FuseSpirals/ammonite.py |
| `patterns/fuse_spirals/whirlpool_pentagon.toml` | FuseSpirals/whirlpool.py |
| `patterns/fuse_spirals/whirlpool_square.toml` | FuseSpirals/whirlpool.py |
| `patterns/fuse_spirals/whirlpool_triangle.toml` | FuseSpirals/whirlpool.py |
| `patterns/lang_tiling/chicken_wire_60.toml` | LangTiling.ipynb, cell 12 (zero-based) |
| `patterns/lang_tiling/huffman.toml` | LangTiling.ipynb, cell 19 (zero-based) |
| `patterns/lang_tiling/mars_experimental.toml` | LangTiling.ipynb, cell 20 (zero-based) |
| `patterns/lang_tiling/miura_15.toml` | LangTiling.ipynb, cell 16 (zero-based) |
| `patterns/lang_tiling/miura_30.toml` | LangTiling.ipynb, cell 16 (zero-based) |
| `patterns/lang_tiling/miura_45.toml` | LangTiling.ipynb, cell 16 (zero-based) |
| `patterns/lang_tiling/miura_60.toml` | LangTiling.ipynb, cell 16 (zero-based) |
| `patterns/lang_tiling/miura_75.toml` | LangTiling.ipynb, cell 16 (zero-based) |
| `patterns/lang_tiling/miura_shift.toml` | LangTiling.ipynb, cell 18 (zero-based) |
| `patterns/lang_tiling/yoshimura_60.toml` | LangTiling.ipynb, cell 14 (zero-based) |
| `patterns/yoshi_sines/acorns.toml` | YoshiSines.ipynb, cell 17 (zero-based) |
| `patterns/yoshi_sines/phase_shift.toml` | YoshiSines.ipynb, cell 28 (zero-based) |
| `patterns/yoshi_sines/phase_varied.toml` | YoshiSines.ipynb, cell 30 (zero-based) |
| `patterns/yoshi_sines/shifting_lengths.toml` | YoshiSines.ipynb, cell 21 (zero-based) |
| `patterns/yoshi_sines/shifting_straight.toml` | YoshiSines.ipynb, cell 23 (zero-based) |
| `patterns/yoshi_sines/single_10.toml` | YoshiSines.ipynb, cell 9 (zero-based) |
| `patterns/yoshi_sines/single_34.toml` | YoshiSines.ipynb, cell 10 (zero-based) |
| `patterns/yoshi_sines/stacked_10.toml` | YoshiSines.ipynb, cell 14 (zero-based) |
| `patterns/yoshi_sines/straight_20.toml` | YoshiSines.ipynb, cell 19 (zero-based) |
| `patterns/yoshi_sines/straight_60.toml` | YoshiSines.ipynb, cell 15 (zero-based) |

KateTess `pretty22` comes from cell 14 and `generic_organic` from cell 15.
The pretty22 width 0.99 matches the sampled N=200 kernel. Gaussian sigma is
approximately the old `std / N`; `rolling_wave` uses phase_step=1 because
notebook o0.5 on doubled motifs shifted twice as far. ShrinkingSine advance=-2.6
retains the rounded `cr` value in motif-width units. The symbol cheatsheet
includes the first row of `symbology_overviewA`.

### Pretty22 reference

`pretty22_reference.npz` contains the 19 original 2D row arrays from cell 14 of
`KateTess (1).ipynb`, generated using its curve classes and interpreter definitions
in cells 3, 4, and 6. Kernel: Agnesi, angle=270, N=200, horiz_d=1,
curve_h_of_c=1.0 (the explicit setup in cell 4 preceding pretty22).

Only those definitions were evaluated, with NumPy, Python math, and plotting
disabled. No notebook downloads or installation commands were executed.
Arrays preserve NaN gaps, duplicated endpoints, and the old sample-based phase.
The regression test compares the new geometric paths with this independent
reference. Small phase/gap artifacts are deliberately not reproduced.

### Lang tilings and Yoshimura sines

`lang_yoshi_reference.npz` stores 242 original plotted rows/curves for 18 examples.
`lang_yoshi_reference.json` maps each example to its ordered plot colors; arrays
are named EXAMPLE_000, EXAMPLE_001, etc. No test depends on notebook execution.

Straight tilings were captured from `LangTiling/LangTiling.ipynb`, executing
the original curve container and interpreter definitions (cells 4 and 8), then
example cells 12, 14, 16, 18, 19 and 20. The export function was replaced with
a collector calling the original interpret_line. For these straight-only
tokens, a stand-in kernel supplied exactly the required height (1), sample
count (500, or 200 for Mars), and sampled horizontal extents. Kernel y shape
does not enter any of these patterns. This also avoids Mars's reference to an
algebraic_kernel definition that is absent from that notebook.

Sines were captured from `LangTiling/YoshiSines.ipynb`, using the original
rotate, yoshimuraSine and shiftingYoshiSines functions (cells 5, 7 and 12).
Examples are cells 9, 10, 14, 15, 17, 19, 21 and 23. A plot collector captured
the computed arrays before visual x-limit cropping. No SciPy, plotting,
downloads, installation commands, or SVG writing were needed for capture.

Straight migrations complete the old sample-truncated endpoints and align the
dividers, so those comparisons allow the accumulated sampling discrepancy.
The eight sine migrations preserve the analytic functions within the fitting
tolerance. Later notebook phase experiments are intentionally corrected and
tested against analytic phase/frequency behavior rather than the buggy arrays.

### Fuse whirlpools and ammonites

`fuse_reference.npz` captures seven examples from the original
`FuseSpirals/whirlpool.py` and `FuseSpirals/ammonite.py` definitions.
`fuse_reference.json` records parameters using current setting names and
plot colors. Its source-hash mapping was empty at consolidation. Only imports, classes, and functions were evaluated; module-level
example calls were excluded. Matplotlib used its noninteractive Agg backend,
with saving and display disabled. No original files were changed.

Whirlpool arrays contain the original triangle Path vertices and cut outline.
Ammonite arrays contain the original 101-point plotted rows and Polygon outline;
RGBA colors were normalized to r/b. The ca30/sa12 example reconstructs the
parameters encoded in the saved filename; the pentagon is a parameter variation.
The spaced example follows the actual ca=30 call despite its ca45 filename.

The new straight segments reproduce the original geometry, with independent
coordinate comparisons. Native-outline export intentionally omits crease
portions on cut edges and deduplicates shared edges. Fixture comparisons run
before that export cleanup. Tests consume these saved arrays without needing
Matplotlib, the old scripts, or notebook execution.

### Elecia shells

`elecia_shells_reference.npz` contains 858 arrays captured from 17 runs of the
original `shells/turbinator.py`, `turbinator2.py`, `lommel_shellgen.py`, and
`curlpool.py`. The archived capture metadata below records original parameters and SHA-256
source hashes, including the shared `point.py`. JSON retains numeric settings
and array descriptions. Captures evaluated imports/classes/functions
only, used Matplotlib Agg, disabled file saves and display, and did not alter
any original files. No test needs Matplotlib or the source scripts at runtime.

Turbinator's old `cutAtIntersection` was replaced by an identity function only
during capture, preserving untrimmed analytic curves and the original kite
outline. Lommel and Turbinator arrays retain their sampled quadratic coordinates;
their handles are recovered from the exact midpoint. Conch/Curlpool/Alicorn
arrays preserve Matplotlib vertices and path codes directly. Tests compare
unclipped geometry independently of stroke order and direction. Separate export
tests check actual curve clipping and supported SVG commands.

The straight/curved planispiral and asymmetric examples, conch bottom extension,
all five active Lommel calls, and both active Curlpool plotting modes are covered.
Additional parameter runs cover growth with an uncut tip, curved Curlpool edges,
and the Curlpool bottom extension. Diagnostic plot colors are not interpreted as
fold directions for Conch/Curlpool/Alicorn; the migration documents their explicit
assignment defaults.

The Elecia shell addition is currently set aside. Its fixture files remain
archived data and are not exercised by the active test suite.

<details>
<summary>Archived Elecia shell capture metadata</summary>

| Source | SHA-256 |
| --- | --- |
| `turbinator.py` | `c338ff216fc0aa5e02db5b325fe857f37aabdead5670de71fa6dba69099b690c` |
| `turbinator2.py` | `fa4f606fb8765d80026a717c9f62ed921032f0fa67b873cd84f9e05592e57db8` |
| `lommel_shellgen.py` | `b3aff7db939ff5125cc31f92f9c9b01596bfe19d24f70d63079c8b5c569f46fc` |
| `curlpool.py` | `343675e735a5c71cbd660344efb4019487c3c32d7994b122983ed0cca4c1e150` |
| `point.py` | `3c04882a0907daad038e926e18bcbd74531b10e207d6c9e921a51cec4673434f` |

| Case | Source | Capture parameters |
| --- | --- | --- |
| `planispiral_straight` | `turbinator` | `caL=25, caR=25, saL=17, saR=17, N=10` |
| `turbinate_straight` | `turbinator` | `caL=25, caR=25, saL=20, saR=14, N=10` |
| `planispiral_curved` | `turbinator` | `caL=25, caR=25, saL=17, saR=17, N=25, curve_fun="ptb_sumxdiv095_avey", kite=1` |
| `turbinate_curved` | `turbinator` | `caL=0, caR=15, saL=35, saR=25, N=20, curve_fun="ptb_sumxdiv095_avey", kite=1` |
| `turbinate_tall` | `turbinator` | `caL=0, caR=15, saL=35, saR=25, N=20, curve_fun="ptb_sumxdiv0975_avey", kite=1` |
| `growth_tip` | `turbinator` | `caL=15, caR=15, saL=12, saR=15, N=8, curve_fun="ptb_sumxdiv090_avey", cutProtoconch=false, addAngle=0.01` |
| `conch_straight` | `turbinator2` | `caL=0, caR=15, saL=35, saR=25, N=10, cut_bottom_func="longer_bottom"` |
| `conch_curved` | `turbinator2` | `caL=0, caR=15, saL=35, saR=25, N=10, curve_fun="ptb_sumxdiv0975_avey", cut_bottom_func="longer_bottom"` |
| `lommel_straight_double` | `lommel_shellgen` | `r=1.08, N=16, cf_fun="ptb_pt1", cd_fun="ptb_pt1", offset="offset_mult02"` |
| `nautilus_halfshell` | `lommel_shellgen` | `r=1.08, N=16, double=false, cf_fun="ptb_sumxdiv21_avey", cd_fun="ptb_sumxdiv21_avey", offset="offset_mult02"` |
| `lommel_double_108` | `lommel_shellgen` | `r=1.08, N=10, cf_fun="ptb_sumxdiv21_avey", cd_fun="ptb_sumxdiv21_avey", offset="offset_mult02"` |
| `lommel_double_120` | `lommel_shellgen` | `r=1.2, N=10, cf_fun="ptb_sumxdiv21_avey", cd_fun="ptb_sumxdiv21_avey", offset="offset_mult02"` |
| `lommel_double_130` | `lommel_shellgen` | `r=1.3, N=10, cf_fun="ptb_sumxdiv21_avey", cd_fun="ptb_sumxdiv21_avey", offset="offset_mult02"` |
| `curlpool_tip` | `curlpool` | `polygon_sides=3, rotation_rho=10, spirality_sigma=30, N=8, curve=1.0, cut_tip=false` |
| `curlpool_curved` | `curlpool` | `polygon_sides=3, rotation_rho=10, spirality_sigma=20, N=6, curve=0.8, cut_tip=false` |
| `curlpool_extended` | `curlpool` | `polygon_sides=3, rotation_rho=10, spirality_sigma=20, N=6, curve=0.8, cut_tip=false, cut_bottom_func="longer_bottom"` |
| `alicorn` | `curlpool` | `polygon_sides=3, rotation_rho=10, spirality_sigma=20, N=6, curve=1.0, cut_tip=false, plot_function="put_curves_on_fig"` |

</details>
