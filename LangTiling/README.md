# Lang tilings with CreaseGen

The examples from both notebooks now run locally through
[CreaseGen](../creasegen/README.md), with settings in TOML. The notebooks
remain historical source material; the new generator and tests do not need
Colab or Jupyter.

From the `creasegen` directory:

```powershell
python creasegen.py patterns/lang_tiling/miura_shift.toml --preview
python creasegen.py patterns/yoshi_sines/acorns.toml --preview
```

Each command writes simulator and Cricut SVGs, plus the optional preview, under
`creasegen/output/lang_tiling/` or `output/yoshi_sines/`. Length, boundary,
tolerance, and export settings use the same CreaseGen conventions.

The straight-line notebook explores Robert J. Lang's
[Twists, Tilings, Tessellations](https://www.amazon.com/Twists-Tilings-Tessellations-Mathematical-Geometric/dp/1568812329/).
The curved notebook extends its Yoshimura experiments with sine creases.

## Straight tilings

Files live in [patterns/lang_tiling](../creasegen/patterns/lang_tiling).
They use the existing text language and repeat operations, with kernel width
and height both 1 so that F/S dimensions and h spacing are direct pattern units.
The kernel's curve shape has no effect on these straight segments.

| TOML file | Original example (zero-based cell) |
| --- | --- |
| chicken_wire_60.toml | Chicken wire, 60 degrees, 2 columns, 4 pairs (12) |
| yoshimura_60.toml | Yoshimura, 60 degrees, 2 columns, 4 rows (14) |
| miura_15.toml | Miura at 15 degrees (16) |
| miura_30.toml | Miura at 30 degrees (16) |
| miura_45.toml | Miura at 45 degrees (16) |
| miura_60.toml | Miura at 60 degrees (16) |
| miura_75.toml | Miura at 75 degrees (16) |
| miura_shift.toml | Alternating assignments, 45 down to 5 degrees (18) |
| huffman.toml | Huffman_1_.5 experiment (19) |
| mars_experimental.toml | Mars_broken experiment (20) |

Change repeat counts to add rows; change the F/S tokens to change diagonals.
For a unit horizontal span at angle alpha, the vertical dimension is tan(alpha).
TOML contains its numeric value, not an expression evaluator. A horizontal span
of w needs a diagonal height of w*tan(alpha). Update h spacing and the | segments
as appropriate for that pattern. Adding columns also requires extending the
diagonal motifs and their vertical dividers.

The old f/s arrays stopped just short of their theoretical endpoints, and their
gap widths used another sample-dependent length. The new patterns use complete
unit spans so dividers align with the diagonals. These small dimensional changes
are intentional. Pure h rows replace the shifting Miura's all-NaN spacer rows.

The notebook's fold assignments are retained. In particular, the basic Miura
examples were diagnostic drawings, not complete mountain/valley assignments;
the shifting Miura example alternates assignments. Chicken wire was noted to
self-intersect, and Mars remains an experimental layout. Conversion does not
establish successful folding.

## Yoshimura sines

Files live in [patterns/yoshi_sines](../creasegen/patterns/yoshi_sines).
Their `[pattern.yoshimura_sines]` tables generate true sine curves, approximated
by cubic Beziers at `output.tolerance`. An amplitude of zero produces exact
straight lines. These patterns do not use a `[kernel]` table.

| TOML file | Original example (zero-based cell) |
| --- | --- |
| single_10.toml | Single set, 10 degrees (9) |
| single_34.toml | Single set, 34 degrees, normalized diagonal frequency (10) |
| stacked_10.toml | Four stacked sets (14) |
| straight_60.toml | Four straight sets at 60 degrees (15) |
| acorns.toml | Four acorn-like sets at 35.5 degrees (17) |
| straight_20.toml | Eight straight sets at 20 degrees (19) |
| shifting_lengths.toml | Changing lengths and starts, with sine waves (21) |
| shifting_straight.toml | Exaggerated length/start changes, straight lines (23) |
| phase_shift.toml | Six sets with shifting phase (28) |
| phase_varied.toml | Eight sets using saved random start values (30) |

The main [CreaseGen README](../creasegen/README.md#yoshimura-sine-settings)
documents every setting.

The first eight examples retain the original analytic equations, including the
notebook's definition of normalize. Plot-only x limits are now actual curve
clipping. All examples get a black boundary by default; it can be disabled.

The last two examples implement the intended continuous phase shift instead of
rolling sampled arrays. The old code used the horizontal samples for the
diagonals and therefore lost diagonal normalization on shifted rows. They now
use each curve's own sine function and work at start zero without division.
The green downward diagonals were diagnostic; they now default to blue valley
folds instead of exporting as cuts. Their geometry is deliberately not an exact
copy of the buggy saved plots.

`phase_varied.toml` records the actual starts used by the saved run: the initial
zero followed by its first seven printed random values. The eighth printed
value was computed after the final row and was never drawn. Runs are now
reproducible; edit `starts` to vary them.

## Checks

Regression fixtures preserve geometry from the original notebook functions for
all 10 straight tilings and the first 8 sine examples. Tests compare against
those independent samples, check sine approximation error after physical
scaling/rotation, exercise the corrected phase behavior, and export every TOML
to both SVG profiles. No extra libraries were added.

These checks cover geometry and SVG structure. The new examples have not been
verified for mesh continuity in the simulator or physically scored/folded.
