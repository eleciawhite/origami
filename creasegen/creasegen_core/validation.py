"""Shared TOML validation and crease assignment colors."""

import math

import numpy as np


COLORS = {
    "red": "#ff0000",
    "blue": "#0000ff",
    "black": "#000000",
    "green": "#00ff00",
    "yellow": "#ffff00",
    "magenta": "#ff00ff",
}


def only_keys(table, allowed, context):
    if not isinstance(table, dict):
        raise ValueError(f"{context} must be a TOML table")
    extra = set(table) - set(allowed)
    if extra:
        unknown = ", ".join(sorted(extra))
        raise ValueError(f"{context}: unknown setting(s): {unknown}")


def number(value, context):
    if isinstance(value, bool):
        raise ValueError(f"{context} must be a finite number")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{context} must be a finite number")
    return value


def count(value, context):
    n = number(value, context)
    if not n.is_integer() or not 1 <= n <= 10000:
        raise ValueError(f"{context} must be an integer from 1 to 10000")
    return int(n)


def pair(value, context):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{context} must be [x, y]")
    return np.array([number(v, context) for v in value])


def line_list(value, context):
    if not isinstance(value, list):
        raise ValueError(f"{context} must be an array of pattern strings")
    if not all(isinstance(v, str) for v in value):
        raise ValueError(f"{context} must be an array of pattern strings")
    return value


def color_name(value):
    value = "black" if value == "blk" else value
    if value not in COLORS:
        raise ValueError(f'Unknown color {value!r}; use {", ".join(COLORS)}')
    return value
