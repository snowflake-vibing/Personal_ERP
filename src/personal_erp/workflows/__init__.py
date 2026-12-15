"""Experimental workflow orchestrators (Draft) for Personal ERP."""

from __future__ import annotations

from typing import Any

__all__ = [
    "MANDATORY_STEPS",
    "PersonalReflectionSession",
    "STEPS",
    "WORKFLOW_ID",
    "WORKFLOW_VERSION",
    "WeeklyReviewSession",
]


def __getattr__(name: str) -> Any:
    if name in {"MANDATORY_STEPS", "PersonalReflectionSession", "STEPS", "WORKFLOW_ID", "WORKFLOW_VERSION"}:
        from . import personal_reflection

        return getattr(personal_reflection, name)
    if name == "WeeklyReviewSession":
        from .weekly_review import WeeklyReviewSession

        return WeeklyReviewSession
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
