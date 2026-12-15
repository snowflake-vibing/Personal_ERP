"""Local data collectors (Draft / Experimental) for Personal ERP."""

from __future__ import annotations

from typing import Any

__all__ = [
    "fetch_activitywatch_summary",
    "persist_activitywatch_summary",
    "summarize_activitywatch_events",
]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from . import activitywatch

        return getattr(activitywatch, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
