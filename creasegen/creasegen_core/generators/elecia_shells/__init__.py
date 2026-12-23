"""Elecia's shell family: turbinator (full or half), conch, curlpool and alicorn."""

from typing import Any

from . import curlpool, turbinator
from .common import Result


def elecia_shells(settings: dict[str, Any]) -> Result:
    if not isinstance(settings, dict):
        raise ValueError("pattern.elecia_shells must be a TOML table")
    model = settings.get("model", "turbinator")
    if model in ("turbinator", "conch"):
        return turbinator.generate(settings, conch=model == "conch")
    if model in ("curlpool", "alicorn"):
        return curlpool.generate(settings, alicorn=model == "alicorn")
    raise ValueError(
        "Shell model must be turbinator, conch, curlpool or alicorn"
    )
