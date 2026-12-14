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
