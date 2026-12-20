"""Elecia's shell family: turbinator, conch, lommel, curlpool and alicorn."""

from typing import Any

from . import curlpool, lommel, turbinator
from .common import Result


def elecia_shells(settings: dict[str, Any]) -> Result:
    if not isinstance(settings, dict):
        raise ValueError("pattern.elecia_shells must be a TOML table")
    model = settings.get("model", "turbinator")
    if model in ("turbinator", "conch"):
        return turbinator.generate(settings, conch=model == "conch")
    if model == "lommel":
        return lommel.generate(settings)
    if model in ("curlpool", "alicorn"):
        return curlpool.generate(settings, alicorn=model == "alicorn")
    raise ValueError(
        "Shell model must be turbinator, conch, lommel, curlpool or alicorn"
    )
