"""Domain models, enums, and authorization context for Functional Memory v0.1."""

from __future__ import annotations

from enum import Enum
from typing import FrozenSet

from pydantic import BaseModel, Field


class EpistemicType(str, Enum):
    OBSERVED_DATA = "observed_data"
    USER_REPORTED = "user_reported"
    AI_INFERENCE = "ai_inference"
    PROVISIONAL_HYPOTHESIS = "provisional_hypothesis"


class VerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    OUTDATED = "outdated"
    SUPERSEDED = "superseded"
    DISPUTED = "disputed"


class SensitivityLevel(str, Enum):
    PUBLIC_SAFE = "public_safe"
    INTERNAL = "internal"
    SENSITIVE = "sensitive"
    RESTRICTED = "restricted"

    @property
    def rank(self) -> int:
        return {
            SensitivityLevel.PUBLIC_SAFE: 1,
            SensitivityLevel.INTERNAL: 2,
            SensitivityLevel.SENSITIVE: 3,
            SensitivityLevel.RESTRICTED: 4,
        }[self]


class WorkflowRunState(str, Enum):
    INITIATED = "Initiated"
    PREPARING = "Preparing"
    RUNNING = "Running"
    AWAITING_HUMAN_INPUT = "Awaiting Human Input"
    PAUSED = "Paused"
    COMPLETED = "Completed"
    FAILED = "Failed"
    CANCELLED = "Cancelled"


class Role(str, Enum):
    READER = "reader"
    WRITER = "writer"
    OWNER = "owner"


ROLE_SCOPES: dict[Role, FrozenSet[str]] = {
    Role.READER: frozenset({"memory:read"}),
    Role.WRITER: frozenset({"memory:read", "memory:write", "workflow:run"}),
    Role.OWNER: frozenset({"memory:read", "memory:write", "memory:correct", "memory:export", "workflow:run"}),
}


class ActorContext(BaseModel):
    """Caller identity and least-privilege capability context."""

    owner_id: str = Field(..., min_length=1)
    actor_id: str = Field(..., min_length=1)
    role: Role
    max_sensitivity: SensitivityLevel = SensitivityLevel.INTERNAL
    scopes: FrozenSet[str] = Field(default_factory=frozenset)

    def effective_scopes(self) -> FrozenSet[str]:
        return self.scopes if self.scopes else ROLE_SCOPES[self.role]


class PermissionDeniedError(PermissionError):
    """Raised when an actor lacks ownership, scope, or sensitivity clearance."""


class NotFoundError(LookupError):
    """Raised when a requested record does not exist for the owner."""


class ConflictError(RuntimeError):
    """Raised on invalid state transition or optimistic checkpoint conflict."""
