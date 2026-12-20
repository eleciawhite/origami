# Geometry reference fixtures

The NPZ files contain fixed numeric reference arrays. JSON files describe their
cases and colors. Tests read them directly; no plotting libraries are needed.

| Files | Contents |
| --- | --- |
| `pretty22_reference.npz` | 19 sampled rows, including NaN gaps |
| `lang_yoshi_reference.npz` / `.json` | 242 rows and curves for 18 cases, with color metadata |
| `fuse_reference.npz` / `.json` | Seven whirlpool/ammonite cases, outlines, parameters, and colors |
| `elecia_shells_reference.npz` / `.json` | Archived data for the shelved shell addition; not used by the active tests |

[Capture provenance and interpretation](../../README.md#reference-data-provenance).
