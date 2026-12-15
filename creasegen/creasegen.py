#!/usr/bin/env python3
"""Generate cubic Bezier crease patterns from TOML. Python 3.11+ and NumPy."""
import argparse
from collections.abc import Sequence
from importlib import import_module
from pathlib import Path
import sys

from creasegen_core import build_project, load_config
from creasegen_core.export import write_preview, write_svg


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="TOML pattern file")
    parser.add_argument(
        "--target",
        choices=["both", "simulator", "cricut"],
        help="override output.target (default: both)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="override destination; relative to the current directory",
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="also save a PNG preview (requires Matplotlib)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate/build/report without writing files",
    )
    parser.add_argument(
        "--expanded",
        action="store_true",
        help="print the expanded text pattern",
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        project = build_project(config)
        settings = config.get("output", {})
        target = args.target or settings.get("target", "both")
        if args.output_dir is not None:
            directory = args.output_dir
        else:
            directory = args.config.resolve().parent / settings.get(
                "directory", "output"
            )
        if args.expanded:
            print("\n".join(project.expanded_lines))
        size = project.page[1] - project.page[0]
        cubics = sum(
            len(segment.points) == 4
            for stroke in project.strokes
            for segment in stroke.segments
        )
        lines = sum(
            len(segment.points) == 2
            for stroke in project.strokes
            for segment in stroke.segments
        )
        print(
            f"{project.name}: {size[0]:.2f} x {size[1]:.2f} mm; "
            f"{cubics} cubic segments, {lines} straight segments; "
            f"tolerance {project.tolerance_mm:g} mm"
        )
        if project.removed_duplicates:
            print(
                f"Removed {project.removed_duplicates} "
                "duplicate/zero-length segments."
            )
        for warning in project.warnings:
            print("Note: " + warning)
        if args.check:
            return 0
        if args.preview:
            # Check the optional dependency before writing the requested files.
            import_module("matplotlib")
        targets = ["simulator", "cricut"] if target == "both" else [target]
        for export_target in targets:
            path = directory / f"{project.name}_{export_target}.svg"
            write_svg(project, path, export_target)
            print(path.resolve())
        if args.preview:
            path = directory / f"{project.name}_preview.png"
            write_preview(project, path)
            print(path.resolve())
        return 0
    except (
        OSError,
        ValueError,
        TypeError,
        OverflowError,
        ImportError,
    ) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
