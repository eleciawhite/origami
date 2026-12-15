# Notebook reference

`pretty22_legacy.npz` contains the 19 original 2D row arrays from cell 14 of
`KateTess (1).ipynb`, generated using its curve classes and interpreter definitions
in cells 3, 4, and 6. Kernel: Agnesi, angle=270, N=200, horiz_d=1,
curve_h_of_c=1.0 (the explicit setup in cell 4 preceding pretty22).

Only those definitions were evaluated, with NumPy, Python math, and plotting
disabled. No notebook downloads or installation commands were executed.
Arrays preserve NaN gaps, duplicated endpoints, and the old sample-based phase.
The regression test compares the new geometric paths with this independent
reference. Small phase/gap artifacts are deliberately not reproduced.

## Lang tilings and Yoshimura sines

`lang_yoshi_legacy.npz` stores 242 original plotted rows/curves for 18 examples.
`lang_yoshi_legacy.json` maps each example to its ordered plot colors; arrays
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
