"""SQLAlchemy-backed Functional Memory v0.1 store with authorization, idempotency, audit, and checkpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    and_,
    create_engine,
    desc,
    insert,
    select,
    text,
    update,
)
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.pool import StaticPool

from .models import (
    ActorContext,
    ConflictError,
    EpistemicType,
    NotFoundError,
    PermissionDeniedError,
    SensitivityLevel,
    VerificationStatus,
    WorkflowRunState,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid.uuid4())


def _build_metadata() -> MetaData:
    md = MetaData()

    Table(
        "workflow_runs",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("workflow_id", Text, nullable=False),
        Column("workflow_version", Text, nullable=False),
        Column("status", Text, nullable=False),
        Column("timebox_minutes", Integer, nullable=True),
        Column("inputs", JSON, nullable=False),
        Column("completed_steps", JSON, nullable=False),
        Column("pending_steps", JSON, nullable=False),
        Column("intermediate_results", JSON, nullable=False),
        Column("pending_decisions", JSON, nullable=False),
        Column("confirmed_actions", JSON, nullable=False),
        Column("unconfirmed_actions", JSON, nullable=False),
        Column("checkpoint_version", Integer, nullable=False),
        Column("source", Text, nullable=False),
        Column("schema_version", Text, nullable=False),
        Column("idempotency_key", Text, nullable=True),
        Column("started_at", DateTime(timezone=True), nullable=False),
        Column("ended_at", DateTime(timezone=True), nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_workflow_runs_idemp"),
    )

    Table(
        "personal_context",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("context_key", Text, nullable=False, index=True),
        Column("category", Text, nullable=False),
        Column("content", JSON, nullable=False),
        Column("epistemic_type", Text, nullable=False),
        Column("verification_status", Text, nullable=False),
        Column("sensitivity_level", Text, nullable=False),
        Column("source", Text, nullable=False),
        Column("workflow_run_id", Uuid(as_uuid=False), ForeignKey("workflow_runs.id"), nullable=True),
        Column("evidence_refs", JSON, nullable=False),
        Column("revision", Integer, nullable=False),
        Column("supersedes_id", Uuid(as_uuid=False), nullable=True),
        Column("validity_start", DateTime(timezone=True), nullable=False),
        Column("validity_end", DateTime(timezone=True), nullable=True),
        Column("schema_version", Text, nullable=False),
        Column("idempotency_key", Text, nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_personal_context_idemp"),
    )

    Table(
        "goals",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("title", Text, nullable=False),
        Column("domain", Text, nullable=False),
        Column("timeframe", Text, nullable=False),
        Column("status", Text, nullable=False),
        Column("target_metrics", JSON, nullable=False),
        Column("progress_summary", JSON, nullable=False),
        Column("epistemic_type", Text, nullable=False),
        Column("verification_status", Text, nullable=False),
        Column("sensitivity_level", Text, nullable=False),
        Column("source", Text, nullable=False),
        Column("workflow_run_id", Uuid(as_uuid=False), ForeignKey("workflow_runs.id"), nullable=True),
        Column("evidence_refs", JSON, nullable=False),
        Column("revision", Integer, nullable=False),
        Column("supersedes_id", Uuid(as_uuid=False), nullable=True),
        Column("schema_version", Text, nullable=False),
        Column("idempotency_key", Text, nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_goals_idemp"),
    )

    Table(
        "observations",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("domain", Text, nullable=False),
        Column("summary", Text, nullable=False),
        Column("payload", JSON, nullable=False),
        Column("observed_at", DateTime(timezone=True), nullable=False),
        Column("epistemic_type", Text, nullable=False),
        Column("verification_status", Text, nullable=False),
        Column("sensitivity_level", Text, nullable=False),
        Column("source", Text, nullable=False),
        Column("workflow_run_id", Uuid(as_uuid=False), ForeignKey("workflow_runs.id"), nullable=True),
        Column("evidence_refs", JSON, nullable=False),
        Column("revision", Integer, nullable=False),
        Column("supersedes_id", Uuid(as_uuid=False), nullable=True),
        Column("schema_version", Text, nullable=False),
        Column("idempotency_key", Text, nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_observations_idemp"),
    )

    Table(
        "event_logs",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("event_type", Text, nullable=False),
        Column("event_time", DateTime(timezone=True), nullable=False),
        Column("payload", JSON, nullable=False),
        Column("epistemic_type", Text, nullable=False),
        Column("verification_status", Text, nullable=False),
        Column("sensitivity_level", Text, nullable=False),
        Column("source", Text, nullable=False),
        Column("workflow_run_id", Uuid(as_uuid=False), ForeignKey("workflow_runs.id"), nullable=True),
        Column("evidence_refs", JSON, nullable=False),
        Column("schema_version", Text, nullable=False),
        Column("idempotency_key", Text, nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_event_logs_idemp"),
    )

    Table(
        "state_snapshots",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("snapshot_type", Text, nullable=False),
        Column("snapshot_time", DateTime(timezone=True), nullable=False),
        Column("state_data", JSON, nullable=False),
        Column("epistemic_type", Text, nullable=False),
        Column("verification_status", Text, nullable=False),
        Column("sensitivity_level", Text, nullable=False),
        Column("source", Text, nullable=False),
        Column("workflow_run_id", Uuid(as_uuid=False), ForeignKey("workflow_runs.id"), nullable=True),
        Column("evidence_refs", JSON, nullable=False),
        Column("revision", Integer, nullable=False),
        Column("supersedes_id", Uuid(as_uuid=False), nullable=True),
        Column("schema_version", Text, nullable=False),
        Column("idempotency_key", Text, nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_state_snapshots_idemp"),
    )

    Table(
        "decision_logs",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("title", Text, nullable=False),
        Column("context", Text, nullable=False),
        Column("options", JSON, nullable=False),
        Column("chosen_option", Text, nullable=False),
        Column("rationale", Text, nullable=False),
        Column("expected_outcome", Text, nullable=True),
        Column("actual_outcome", Text, nullable=True),
        Column("decided_at", DateTime(timezone=True), nullable=False),
        Column("epistemic_type", Text, nullable=False),
        Column("verification_status", Text, nullable=False),
        Column("sensitivity_level", Text, nullable=False),
        Column("source", Text, nullable=False),
        Column("workflow_run_id", Uuid(as_uuid=False), ForeignKey("workflow_runs.id"), nullable=True),
        Column("evidence_refs", JSON, nullable=False),
        Column("revision", Integer, nullable=False),
        Column("supersedes_id", Uuid(as_uuid=False), nullable=True),
        Column("schema_version", Text, nullable=False),
        Column("idempotency_key", Text, nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_decision_logs_idemp"),
    )

    Table(
        "review_results",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("workflow_run_id", Uuid(as_uuid=False), ForeignKey("workflow_runs.id"), nullable=True),
        Column("review_type", Text, nullable=False),
        Column("period_start", DateTime(timezone=True), nullable=False),
        Column("period_end", DateTime(timezone=True), nullable=False),
        Column("summary", Text, nullable=False),
        Column("insights", JSON, nullable=False),
        Column("next_actions", JSON, nullable=False),
        Column("unfinished_items", JSON, nullable=False),
        Column("missing_data_markers", JSON, nullable=False),
        Column("epistemic_type", Text, nullable=False),
        Column("verification_status", Text, nullable=False),
        Column("sensitivity_level", Text, nullable=False),
        Column("source", Text, nullable=False),
        Column("evidence_refs", JSON, nullable=False),
        Column("schema_version", Text, nullable=False),
        Column("idempotency_key", Text, nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_review_results_idemp"),
    )

    Table(
        "feedback",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("workflow_run_id", Uuid(as_uuid=False), ForeignKey("workflow_runs.id"), nullable=True),
        Column("rating", Integer, nullable=True),
        Column("usefulness", Text, nullable=True),
        Column("friction_notes", Text, nullable=True),
        Column("proposed_changes", JSON, nullable=False),
        Column("sensitivity_level", Text, nullable=False),
        Column("source", Text, nullable=False),
        Column("schema_version", Text, nullable=False),
        Column("idempotency_key", Text, nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
        UniqueConstraint("owner_id", "idempotency_key", name="uq_feedback_idemp"),
    )

    Table(
        "audit_logs",
        md,
        Column("id", Uuid(as_uuid=False), primary_key=True),
        Column("owner_id", Text, nullable=False, index=True),
        Column("actor_id", Text, nullable=False),
        Column("action", Text, nullable=False),
        Column("target_table", Text, nullable=False),
        Column("target_id", Uuid(as_uuid=False), nullable=True),
        Column("outcome", Text, nullable=False),
        Column("reason", Text, nullable=True),
        Column("metadata", JSON, nullable=False),
        Column("created_at", DateTime(timezone=True), nullable=False),
    )

    return md


SENSITIVITY_TABLES = {
    "personal_context",
    "goals",
    "observations",
    "event_logs",
    "state_snapshots",
    "decision_logs",
    "review_results",
    "feedback",
}

REVISIONABLE_TABLES = {
    "personal_context",
    "goals",
    "observations",
    "state_snapshots",
    "decision_logs",
}

ALL_MEMORY_TABLES = SENSITIVITY_TABLES | {"workflow_runs"}


class MemoryStore:
    """Narrow, authorized interface to Functional Memory v0.1."""

    def __init__(self, database_url: str = "sqlite:///personal_erp_dev.db") -> None:
        self.database_url = database_url
        engine_kwargs: dict[str, Any] = {"future": True}
        if database_url.startswith("sqlite"):
            engine_kwargs["connect_args"] = {"check_same_thread": False}
            if database_url in {"sqlite://", "sqlite:///:memory:"}:
                engine_kwargs["poolclass"] = StaticPool
        self.engine: Engine = create_engine(database_url, **engine_kwargs)
        self.metadata = _build_metadata()
        self.tables = self.metadata.tables

    def initialize(self) -> None:
        """Create tables if not already present (for local SQLite/dev testing)."""
        self.metadata.create_all(self.engine)

    def close(self) -> None:
        """Dispose underlying database engine connections."""
        self.engine.dispose()

    def _set_pg_rls_context(self, conn: Connection, actor: ActorContext) -> None:
        if self.engine.dialect.name == "postgresql":
            conn.execute(
                text("SELECT set_config('app.current_owner_id', :owner_id, true)"),
                {"owner_id": actor.owner_id},
            )
            conn.execute(
                text("SELECT set_config('app.max_sensitivity', :max_sens, true)"),
                {"max_sens": actor.max_sensitivity.value},
            )

    def _write_audit(
        self,
        owner_id: str,
        actor_id: str,
        action: str,
        target_table: str,
        outcome: str,
        target_id: Optional[str] = None,
        reason: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        with self.engine.begin() as conn:
            if self.engine.dialect.name == "postgresql":
                conn.execute(
                    text("SELECT set_config('app.current_owner_id', :owner_id, true)"),
                    {"owner_id": owner_id},
                )
            conn.execute(
                insert(self.tables["audit_logs"]).values(
                    id=_new_id(),
                    owner_id=owner_id,
                    actor_id=actor_id,
                    action=action,
                    target_table=target_table,
                    target_id=target_id,
                    outcome=outcome,
                    reason=reason,
                    metadata=metadata or {},
                    created_at=_utcnow(),
                )
            )

    def _authorize(
        self,
        actor: ActorContext,
        target_owner_id: str,
        required_scope: str,
        action: str,
        target_table: str,
        sensitivity: Optional[SensitivityLevel] = None,
        target_id: Optional[str] = None,
    ) -> None:
        if actor.owner_id != target_owner_id:
            self._write_audit(
                owner_id=target_owner_id,
                actor_id=actor.actor_id,
                action="denied",
                target_table=target_table,
                target_id=target_id,
                outcome="denied",
                reason=f"owner_mismatch: actor owner '{actor.owner_id}' != '{target_owner_id}'",
            )
            raise PermissionDeniedError("Cross-owner access is denied.")

        if required_scope not in actor.effective_scopes():
            self._write_audit(
                owner_id=target_owner_id,
                actor_id=actor.actor_id,
                action="denied",
                target_table=target_table,
                target_id=target_id,
                outcome="denied",
                reason=f"missing_scope: '{required_scope}'",
            )
            raise PermissionDeniedError(f"Actor lacks required scope '{required_scope}'.")

        if sensitivity is not None and sensitivity.rank > actor.max_sensitivity.rank:
            self._write_audit(
                owner_id=target_owner_id,
                actor_id=actor.actor_id,
                action="denied",
                target_table=target_table,
                target_id=target_id,
                outcome="denied",
                reason=f"sensitivity_exceeded: '{sensitivity.value}' > '{actor.max_sensitivity.value}'",
            )
            raise PermissionDeniedError(
                f"Record sensitivity '{sensitivity.value}' exceeds actor clearance '{actor.max_sensitivity.value}'."
            )

    def _row_to_dict(self, row: Any) -> dict[str, Any]:
        data = dict(row._mapping)
        for k, v in data.items():
            if isinstance(v, datetime):
                data[k] = v.isoformat()
            elif isinstance(v, uuid.UUID):
                data[k] = str(v)
        return data

    def _find_idempotent(
        self,
        conn: Connection,
        table_name: str,
        owner_id: str,
        idempotency_key: Optional[str],
    ) -> Optional[dict[str, Any]]:
        if not idempotency_key:
            return None
        tbl = self.tables[table_name]
        row = conn.execute(
            select(tbl).where(
                and_(tbl.c.owner_id == owner_id, tbl.c.idempotency_key == idempotency_key)
            )
        ).first()
        return self._row_to_dict(row) if row else None

    def _insert_with_idempotency(
        self,
        actor: ActorContext,
        table_name: str,
        values: dict[str, Any],
        sensitivity: Optional[SensitivityLevel],
        action: str = "write",
        required_scope: str = "memory:write",
    ) -> dict[str, Any]:
        owner_id = values["owner_id"]
        self._authorize(
            actor=actor,
            target_owner_id=owner_id,
            required_scope=required_scope,
            action=action,
            target_table=table_name,
            sensitivity=sensitivity,
        )
        tbl = self.tables[table_name]
        with self.engine.begin() as conn:
            self._set_pg_rls_context(conn, actor)
            existing = self._find_idempotent(conn, table_name, owner_id, values.get("idempotency_key"))
            if existing is not None:
                self._write_audit(
                    owner_id=owner_id,
                    actor_id=actor.actor_id,
                    action=action,
                    target_table=table_name,
                    target_id=existing["id"],
                    outcome="allowed",
                    reason="idempotent_replay",
                )
                return existing

            conn.execute(insert(tbl).values(**values))
            created = conn.execute(select(tbl).where(tbl.c.id == values["id"])).one()
            result = self._row_to_dict(created)

        self._write_audit(
            owner_id=owner_id,
            actor_id=actor.actor_id,
            action=action,
            target_table=table_name,
            target_id=result["id"],
            outcome="allowed",
        )
        return result

    # --- Context & Longitudinal Profile ---

    def upsert_context(
        self,
        actor: ActorContext,
        owner_id: str,
        context_key: str,
        category: str,
        content: dict[str, Any],
        epistemic_type: EpistemicType,
        source: str,
        verification_status: VerificationStatus = VerificationStatus.UNVERIFIED,
        sensitivity_level: SensitivityLevel = SensitivityLevel.INTERNAL,
        workflow_run_id: Optional[str] = None,
        evidence_refs: Optional[list[str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Insert a new personal_context entry, or revise the latest active revision for context_key."""
        self._authorize(
            actor=actor,
            target_owner_id=owner_id,
            required_scope="memory:write",
            action="write",
            target_table="personal_context",
            sensitivity=sensitivity_level,
        )
        tbl = self.tables["personal_context"]
        now = _utcnow()
        with self.engine.begin() as conn:
            self._set_pg_rls_context(conn, actor)
            existing = self._find_idempotent(conn, "personal_context", owner_id, idempotency_key)
            if existing is not None:
                return existing

            prev = conn.execute(
                select(tbl)
                .where(
                    and_(
                        tbl.c.owner_id == owner_id,
                        tbl.c.context_key == context_key,
                        tbl.c.verification_status != VerificationStatus.SUPERSEDED.value,
                    )
                )
                .order_by(desc(tbl.c.revision))
                .limit(1)
            ).first()

            revision = 1
            supersedes_id = None
            if prev is not None:
                prev_dict = self._row_to_dict(prev)
                revision = prev_dict["revision"] + 1
                supersedes_id = prev_dict["id"]
                conn.execute(
                    update(tbl)
                    .where(tbl.c.id == supersedes_id)
                    .values(
                        verification_status=VerificationStatus.SUPERSEDED.value,
                        validity_end=now,
                        updated_at=now,
                    )
                )

            new_id = _new_id()
            conn.execute(
                insert(tbl).values(
                    id=new_id,
                    owner_id=owner_id,
                    context_key=context_key,
                    category=category,
                    content=content,
                    epistemic_type=epistemic_type.value,
                    verification_status=verification_status.value,
                    sensitivity_level=sensitivity_level.value,
                    source=source,
                    workflow_run_id=workflow_run_id,
                    evidence_refs=evidence_refs or [],
                    revision=revision,
                    supersedes_id=supersedes_id,
                    validity_start=now,
                    validity_end=None,
                    schema_version="0.1",
                    idempotency_key=idempotency_key,
                    created_at=now,
                    updated_at=now,
                )
            )
            created = conn.execute(select(tbl).where(tbl.c.id == new_id)).one()
            result = self._row_to_dict(created)

        self._write_audit(
            owner_id=owner_id,
            actor_id=actor.actor_id,
            action="write",
            target_table="personal_context",
            target_id=result["id"],
            outcome="allowed",
            metadata={"revision": revision, "supersedes_id": supersedes_id},
        )
        return result

    # --- Historical Memory ---

    def record_observation(
        self,
        actor: ActorContext,
        owner_id: str,
        domain: str,
        summary: str,
        epistemic_type: EpistemicType,
        source: str,
        payload: Optional[dict[str, Any]] = None,
        observed_at: Optional[datetime] = None,
        verification_status: VerificationStatus = VerificationStatus.UNVERIFIED,
        sensitivity_level: SensitivityLevel = SensitivityLevel.INTERNAL,
        workflow_run_id: Optional[str] = None,
        evidence_refs: Optional[list[str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        now = _utcnow()
        return self._insert_with_idempotency(
            actor=actor,
            table_name="observations",
            sensitivity=sensitivity_level,
            values={
                "id": _new_id(),
                "owner_id": owner_id,
                "domain": domain,
                "summary": summary,
                "payload": payload or {},
                "observed_at": observed_at or now,
                "epistemic_type": epistemic_type.value,
                "verification_status": verification_status.value,
                "sensitivity_level": sensitivity_level.value,
                "source": source,
                "workflow_run_id": workflow_run_id,
                "evidence_refs": evidence_refs or [],
                "revision": 1,
                "supersedes_id": None,
                "schema_version": "0.1",
                "idempotency_key": idempotency_key,
                "created_at": now,
                "updated_at": now,
            },
        )

    def log_work_block(
        self,
        actor: ActorContext,
        owner_id: str,
        output_summary: str,
        duration_minutes: float,
        friction_note: Optional[str] = None,
        domain: str = "work",
        source: str = "quick_block_log",
        sensitivity_level: SensitivityLevel = SensitivityLevel.INTERNAL,
        workflow_run_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Record a quick 1-line work block: output summary, duration in minutes, and optional friction."""
        if (
            not isinstance(duration_minutes, (int, float))
            or isinstance(duration_minutes, bool)
            or duration_minutes <= 0
        ):
            raise ValueError("duration_minutes must be a positive number.")
        return self.record_observation(
            actor=actor,
            owner_id=owner_id,
            domain=domain,
            summary=f"[{duration_minutes}m] {output_summary}",
            payload={
                "output_summary": output_summary,
                "duration_minutes": duration_minutes,
                "had_friction": bool(friction_note),
                "friction_note": friction_note,
            },
            epistemic_type=EpistemicType.USER_REPORTED,
            verification_status=VerificationStatus.VERIFIED,
            sensitivity_level=sensitivity_level,
            source=source,
            workflow_run_id=workflow_run_id,
            idempotency_key=idempotency_key,
        )

    def log_daily_nutrition(
        self,
        actor: ActorContext,
        owner_id: str,
        log_date: str,
        meals: list[dict[str, Any]],
        estimated_totals: dict[str, Any],
        assessment_summary: str,
        uncertainty_note: str = "AI rough estimate (~±15-20% without weighed portions)",
        source: str = "daily_nutrition_v0_1",
        sensitivity_level: SensitivityLevel = SensitivityLevel.SENSITIVE,
        workflow_run_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Record user-reported daily meals and AI-estimated nutrition/calorie summary separately."""
        if not isinstance(log_date, str) or not log_date.strip():
            raise ValueError("log_date must be a non-empty string (e.g. YYYY-MM-DD).")
        if not isinstance(meals, list) or len(meals) == 0:
            raise ValueError("meals must be a non-empty list.")

        clean_date = log_date.strip()
        meals_key = f"{idempotency_key}:meals" if idempotency_key else None
        est_key = f"{idempotency_key}:estimate" if idempotency_key else None

        meal_log = self.record_observation(
            actor=actor,
            owner_id=owner_id,
            domain="nutrition",
            summary=f"[{clean_date}] Daily meals ({len(meals)} entries)",
            payload={"log_date": clean_date, "meals": meals},
            epistemic_type=EpistemicType.USER_REPORTED,
            verification_status=VerificationStatus.VERIFIED,
            sensitivity_level=sensitivity_level,
            source=source,
            workflow_run_id=workflow_run_id,
            idempotency_key=meals_key,
        )
        nutrition_estimate = self.record_snapshot(
            actor=actor,
            owner_id=owner_id,
            snapshot_type="daily_nutrition_estimate",
            state_data={
                "log_date": clean_date,
                "estimated_totals": estimated_totals,
                "assessment_summary": assessment_summary,
                "uncertainty_note": uncertainty_note,
                "meal_observation_id": meal_log["id"],
            },
            epistemic_type=EpistemicType.AI_INFERENCE,
            verification_status=VerificationStatus.UNVERIFIED,
            sensitivity_level=sensitivity_level,
            source=source,
            workflow_run_id=workflow_run_id,
            evidence_refs=[meal_log["id"]],
            idempotency_key=est_key,
        )
        return {"meal_log": meal_log, "nutrition_estimate": nutrition_estimate}

    def record_event(
        self,
        actor: ActorContext,
        owner_id: str,
        event_type: str,
        source: str,
        payload: Optional[dict[str, Any]] = None,
        event_time: Optional[datetime] = None,
        epistemic_type: EpistemicType = EpistemicType.OBSERVED_DATA,
        verification_status: VerificationStatus = VerificationStatus.VERIFIED,
        sensitivity_level: SensitivityLevel = SensitivityLevel.INTERNAL,
        workflow_run_id: Optional[str] = None,
        evidence_refs: Optional[list[str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        now = _utcnow()
        return self._insert_with_idempotency(
            actor=actor,
            table_name="event_logs",
            sensitivity=sensitivity_level,
            values={
                "id": _new_id(),
                "owner_id": owner_id,
                "event_type": event_type,
                "event_time": event_time or now,
                "payload": payload or {},
                "epistemic_type": epistemic_type.value,
                "verification_status": verification_status.value,
                "sensitivity_level": sensitivity_level.value,
                "source": source,
                "workflow_run_id": workflow_run_id,
                "evidence_refs": evidence_refs or [],
                "schema_version": "0.1",
                "idempotency_key": idempotency_key,
                "created_at": now,
                "updated_at": now,
            },
        )

    def record_snapshot(
        self,
        actor: ActorContext,
        owner_id: str,
        snapshot_type: str,
        state_data: dict[str, Any],
        epistemic_type: EpistemicType,
        source: str,
        snapshot_time: Optional[datetime] = None,
        verification_status: VerificationStatus = VerificationStatus.UNVERIFIED,
        sensitivity_level: SensitivityLevel = SensitivityLevel.INTERNAL,
        workflow_run_id: Optional[str] = None,
        evidence_refs: Optional[list[str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        now = _utcnow()
        return self._insert_with_idempotency(
            actor=actor,
            table_name="state_snapshots",
            sensitivity=sensitivity_level,
            values={
                "id": _new_id(),
                "owner_id": owner_id,
                "snapshot_type": snapshot_type,
                "snapshot_time": snapshot_time or now,
                "state_data": state_data,
                "epistemic_type": epistemic_type.value,
                "verification_status": verification_status.value,
                "sensitivity_level": sensitivity_level.value,
                "source": source,
                "workflow_run_id": workflow_run_id,
                "evidence_refs": evidence_refs or [],
                "revision": 1,
                "supersedes_id": None,
                "schema_version": "0.1",
                "idempotency_key": idempotency_key,
                "created_at": now,
                "updated_at": now,
            },
        )

    def record_decision(
        self,
        actor: ActorContext,
        owner_id: str,
        title: str,
        context: str,
        chosen_option: str,
        rationale: str,
        source: str,
        options: Optional[list[str]] = None,
        expected_outcome: Optional[str] = None,
        actual_outcome: Optional[str] = None,
        epistemic_type: EpistemicType = EpistemicType.USER_REPORTED,
        verification_status: VerificationStatus = VerificationStatus.VERIFIED,
        sensitivity_level: SensitivityLevel = SensitivityLevel.INTERNAL,
        workflow_run_id: Optional[str] = None,
        evidence_refs: Optional[list[str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        now = _utcnow()
        return self._insert_with_idempotency(
            actor=actor,
            table_name="decision_logs",
            sensitivity=sensitivity_level,
            values={
                "id": _new_id(),
                "owner_id": owner_id,
                "title": title,
                "context": context,
                "options": options or [],
                "chosen_option": chosen_option,
                "rationale": rationale,
                "expected_outcome": expected_outcome,
                "actual_outcome": actual_outcome,
                "decided_at": now,
                "epistemic_type": epistemic_type.value,
                "verification_status": verification_status.value,
                "sensitivity_level": sensitivity_level.value,
                "source": source,
                "workflow_run_id": workflow_run_id,
                "evidence_refs": evidence_refs or [],
                "revision": 1,
                "supersedes_id": None,
                "schema_version": "0.1",
                "idempotency_key": idempotency_key,
                "created_at": now,
                "updated_at": now,
            },
        )

    def upsert_goal(
        self,
        actor: ActorContext,
        owner_id: str,
        title: str,
        domain: str,
        timeframe: str,
        source: str,
        status: str = "active",
        target_metrics: Optional[dict[str, Any]] = None,
        progress_summary: Optional[dict[str, Any]] = None,
        epistemic_type: EpistemicType = EpistemicType.USER_REPORTED,
        verification_status: VerificationStatus = VerificationStatus.VERIFIED,
        sensitivity_level: SensitivityLevel = SensitivityLevel.INTERNAL,
        workflow_run_id: Optional[str] = None,
        evidence_refs: Optional[list[str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        now = _utcnow()
        return self._insert_with_idempotency(
            actor=actor,
            table_name="goals",
            sensitivity=sensitivity_level,
            values={
                "id": _new_id(),
                "owner_id": owner_id,
                "title": title,
                "domain": domain,
                "timeframe": timeframe,
                "status": status,
                "target_metrics": target_metrics or {},
                "progress_summary": progress_summary or {},
                "epistemic_type": epistemic_type.value,
                "verification_status": verification_status.value,
                "sensitivity_level": sensitivity_level.value,
                "source": source,
                "workflow_run_id": workflow_run_id,
                "evidence_refs": evidence_refs or [],
                "revision": 1,
                "supersedes_id": None,
                "schema_version": "0.1",
                "idempotency_key": idempotency_key,
                "created_at": now,
                "updated_at": now,
            },
        )

    # --- Workflow Runs & Checkpoints ---

    def start_workflow_run(
        self,
        actor: ActorContext,
        owner_id: str,
        workflow_id: str,
        workflow_version: str,
        source: str,
        timebox_minutes: Optional[int] = None,
        inputs: Optional[dict[str, Any]] = None,
        pending_steps: Optional[list[str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        now = _utcnow()
        return self._insert_with_idempotency(
            actor=actor,
            table_name="workflow_runs",
            sensitivity=None,
            action="write",
            required_scope="workflow:run",
            values={
                "id": _new_id(),
                "owner_id": owner_id,
                "workflow_id": workflow_id,
                "workflow_version": workflow_version,
                "status": WorkflowRunState.INITIATED.value,
                "timebox_minutes": timebox_minutes,
                "inputs": inputs or {},
                "completed_steps": [],
                "pending_steps": pending_steps or [],
                "intermediate_results": {},
                "pending_decisions": [],
                "confirmed_actions": [],
                "unconfirmed_actions": [],
                "checkpoint_version": 1,
                "source": source,
                "schema_version": "0.1",
                "idempotency_key": idempotency_key,
                "started_at": now,
                "ended_at": None,
                "created_at": now,
                "updated_at": now,
            },
        )

    def save_checkpoint(
        self,
        actor: ActorContext,
        owner_id: str,
        run_id: str,
        expected_checkpoint_version: int,
        status: WorkflowRunState,
        completed_steps: Optional[list[str]] = None,
        pending_steps: Optional[list[str]] = None,
        intermediate_results: Optional[dict[str, Any]] = None,
        pending_decisions: Optional[list[dict[str, Any]]] = None,
        confirmed_actions: Optional[list[str]] = None,
        unconfirmed_actions: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        self._authorize(
            actor=actor,
            target_owner_id=owner_id,
            required_scope="workflow:run",
            action="checkpoint",
            target_table="workflow_runs",
            target_id=run_id,
        )
        tbl = self.tables["workflow_runs"]
        now = _utcnow()
        with self.engine.begin() as conn:
            self._set_pg_rls_context(conn, actor)
            row = conn.execute(
                select(tbl).where(and_(tbl.c.id == run_id, tbl.c.owner_id == owner_id))
            ).first()
            if row is None:
                raise NotFoundError(f"Workflow run '{run_id}' not found.")
            current = self._row_to_dict(row)
            if current["checkpoint_version"] != expected_checkpoint_version:
                raise ConflictError(
                    f"Checkpoint version conflict: expected {expected_checkpoint_version}, "
                    f"found {current['checkpoint_version']}."
                )

            ended_at = now if status in {
                WorkflowRunState.COMPLETED,
                WorkflowRunState.FAILED,
                WorkflowRunState.CANCELLED,
            } else None

            conn.execute(
                update(tbl)
                .where(tbl.c.id == run_id)
                .values(
                    status=status.value,
                    completed_steps=completed_steps if completed_steps is not None else current["completed_steps"],
                    pending_steps=pending_steps if pending_steps is not None else current["pending_steps"],
                    intermediate_results=(
                        intermediate_results if intermediate_results is not None else current["intermediate_results"]
                    ),
                    pending_decisions=(
                        pending_decisions if pending_decisions is not None else current["pending_decisions"]
                    ),
                    confirmed_actions=(
                        confirmed_actions if confirmed_actions is not None else current["confirmed_actions"]
                    ),
                    unconfirmed_actions=(
                        unconfirmed_actions if unconfirmed_actions is not None else current["unconfirmed_actions"]
                    ),
                    checkpoint_version=current["checkpoint_version"] + 1,
                    ended_at=ended_at,
                    updated_at=now,
                )
            )
            updated = conn.execute(select(tbl).where(tbl.c.id == run_id)).one()
            result = self._row_to_dict(updated)

        self._write_audit(
            owner_id=owner_id,
            actor_id=actor.actor_id,
            action="checkpoint",
            target_table="workflow_runs",
            target_id=run_id,
            outcome="allowed",
            metadata={"status": status.value, "checkpoint_version": result["checkpoint_version"]},
        )
        return result

    def resume_workflow_run(self, actor: ActorContext, owner_id: str, run_id: str) -> dict[str, Any]:
        self._authorize(
            actor=actor,
            target_owner_id=owner_id,
            required_scope="workflow:run",
            action="resume",
            target_table="workflow_runs",
            target_id=run_id,
        )
        tbl = self.tables["workflow_runs"]
        with self.engine.begin() as conn:
            self._set_pg_rls_context(conn, actor)
            row = conn.execute(
                select(tbl).where(and_(tbl.c.id == run_id, tbl.c.owner_id == owner_id))
            ).first()
            if row is None:
                raise NotFoundError(f"Workflow run '{run_id}' not found.")
            result = self._row_to_dict(row)

        self._write_audit(
            owner_id=owner_id,
            actor_id=actor.actor_id,
            action="resume",
            target_table="workflow_runs",
            target_id=run_id,
            outcome="allowed",
            metadata={"status": result["status"], "checkpoint_version": result["checkpoint_version"]},
        )
        return result

    def record_review_result(
        self,
        actor: ActorContext,
        owner_id: str,
        summary: str,
        period_start: datetime,
        period_end: datetime,
        source: str,
        workflow_run_id: Optional[str] = None,
        review_type: str = "weekly_review",
        insights: Optional[list[str]] = None,
        next_actions: Optional[list[str]] = None,
        unfinished_items: Optional[list[str]] = None,
        missing_data_markers: Optional[list[str]] = None,
        epistemic_type: EpistemicType = EpistemicType.AI_INFERENCE,
        verification_status: VerificationStatus = VerificationStatus.UNVERIFIED,
        sensitivity_level: SensitivityLevel = SensitivityLevel.SENSITIVE,
        evidence_refs: Optional[list[str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        now = _utcnow()
        return self._insert_with_idempotency(
            actor=actor,
            table_name="review_results",
            sensitivity=sensitivity_level,
            values={
                "id": _new_id(),
                "owner_id": owner_id,
                "workflow_run_id": workflow_run_id,
                "review_type": review_type,
                "period_start": period_start,
                "period_end": period_end,
                "summary": summary,
                "insights": insights or [],
                "next_actions": next_actions or [],
                "unfinished_items": unfinished_items or [],
                "missing_data_markers": missing_data_markers or [],
                "epistemic_type": epistemic_type.value,
                "verification_status": verification_status.value,
                "sensitivity_level": sensitivity_level.value,
                "source": source,
                "evidence_refs": evidence_refs or [],
                "schema_version": "0.1",
                "idempotency_key": idempotency_key,
                "created_at": now,
                "updated_at": now,
            },
        )

    def record_feedback(
        self,
        actor: ActorContext,
        owner_id: str,
        workflow_run_id: Optional[str] = None,
        rating: Optional[int] = None,
        usefulness: Optional[str] = None,
        friction_notes: Optional[str] = None,
        proposed_changes: Optional[list[str]] = None,
        sensitivity_level: SensitivityLevel = SensitivityLevel.INTERNAL,
        source: str = "owner_feedback",
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        now = _utcnow()
        return self._insert_with_idempotency(
            actor=actor,
            table_name="feedback",
            sensitivity=sensitivity_level,
            values={
                "id": _new_id(),
                "owner_id": owner_id,
                "workflow_run_id": workflow_run_id,
                "rating": rating,
                "usefulness": usefulness,
                "friction_notes": friction_notes,
                "proposed_changes": proposed_changes or [],
                "sensitivity_level": sensitivity_level.value,
                "source": source,
                "schema_version": "0.1",
                "idempotency_key": idempotency_key,
                "created_at": now,
                "updated_at": now,
            },
        )

    # --- Correction, Narrow Query, and Export ---

    def correct_record(
        self,
        actor: ActorContext,
        owner_id: str,
        table_name: str,
        record_id: str,
        new_status: VerificationStatus,
        reason: str,
        replacement_fields: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Apply epistemic correction or revision while preserving provenance."""
        if table_name not in REVISIONABLE_TABLES:
            raise ValueError(f"Table '{table_name}' does not support revisions.")

        self._authorize(
            actor=actor,
            target_owner_id=owner_id,
            required_scope="memory:correct",
            action="correct",
            target_table=table_name,
            target_id=record_id,
        )
        tbl = self.tables[table_name]
        now = _utcnow()
        with self.engine.begin() as conn:
            self._set_pg_rls_context(conn, actor)
            row = conn.execute(
                select(tbl).where(and_(tbl.c.id == record_id, tbl.c.owner_id == owner_id))
            ).first()
            if row is None:
                raise NotFoundError(f"Record '{record_id}' not found in '{table_name}'.")
            old = dict(row._mapping)

            conn.execute(
                update(tbl)
                .where(tbl.c.id == record_id)
                .values(verification_status=new_status.value, updated_at=now)
            )

            if replacement_fields:
                new_id = _new_id()
                new_row = dict(old)
                new_row.update(replacement_fields)
                new_row["id"] = new_id
                new_row["revision"] = old["revision"] + 1
                new_row["supersedes_id"] = record_id
                new_row["verification_status"] = replacement_fields.get(
                    "verification_status", VerificationStatus.VERIFIED.value
                )
                new_row["idempotency_key"] = None
                new_row["created_at"] = now
                new_row["updated_at"] = now
                conn.execute(insert(tbl).values(**new_row))
                target_row = conn.execute(select(tbl).where(tbl.c.id == new_id)).one()
            else:
                target_row = conn.execute(select(tbl).where(tbl.c.id == record_id)).one()

            result = self._row_to_dict(target_row)

        self._write_audit(
            owner_id=owner_id,
            actor_id=actor.actor_id,
            action="correct",
            target_table=table_name,
            target_id=result["id"],
            outcome="allowed",
            reason=reason,
            metadata={"original_id": record_id, "new_status": new_status.value},
        )
        return result

    def query_memory(
        self,
        actor: ActorContext,
        owner_id: str,
        table_name: str,
        workflow_run_id: Optional[str] = None,
        verification_status: Optional[VerificationStatus] = None,
        epistemic_type: Optional[EpistemicType] = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Narrow, task-scoped retrieval respecting sensitivity clearance."""
        if table_name not in ALL_MEMORY_TABLES:
            raise ValueError(f"Unsupported memory table '{table_name}'.")
        capped_limit = max(1, min(limit, 100))

        self._authorize(
            actor=actor,
            target_owner_id=owner_id,
            required_scope="memory:read",
            action="read",
            target_table=table_name,
        )

        tbl = self.tables[table_name]
        conditions = [tbl.c.owner_id == owner_id]
        if workflow_run_id is not None and "workflow_run_id" in tbl.c:
            conditions.append(tbl.c.workflow_run_id == workflow_run_id)
        if verification_status is not None and "verification_status" in tbl.c:
            conditions.append(tbl.c.verification_status == verification_status.value)
        if epistemic_type is not None and "epistemic_type" in tbl.c:
            conditions.append(tbl.c.epistemic_type == epistemic_type.value)
        if "sensitivity_level" in tbl.c:
            allowed_levels = [lvl.value for lvl in SensitivityLevel if lvl.rank <= actor.max_sensitivity.rank]
            conditions.append(tbl.c.sensitivity_level.in_(allowed_levels))

        with self.engine.begin() as conn:
            self._set_pg_rls_context(conn, actor)
            rows = conn.execute(
                select(tbl).where(and_(*conditions)).order_by(desc(tbl.c.created_at)).limit(capped_limit)
            ).all()
            results = [self._row_to_dict(r) for r in rows]

        self._write_audit(
            owner_id=owner_id,
            actor_id=actor.actor_id,
            action="read",
            target_table=table_name,
            outcome="allowed",
            metadata={"returned_count": len(results), "limit": capped_limit},
        )
        return results

    def export_owner_memory(self, actor: ActorContext, owner_id: str) -> dict[str, Any]:
        """Export authorized owner records for backup and AI portability."""
        self._authorize(
            actor=actor,
            target_owner_id=owner_id,
            required_scope="memory:export",
            action="export",
            target_table="*",
        )
        allowed_levels = [lvl.value for lvl in SensitivityLevel if lvl.rank <= actor.max_sensitivity.rank]
        export_payload: dict[str, Any] = {
            "schema_version": "0.1",
            "owner_id": owner_id,
            "exported_at": _utcnow().isoformat(),
            "max_sensitivity": actor.max_sensitivity.value,
            "tables": {},
        }
        with self.engine.begin() as conn:
            self._set_pg_rls_context(conn, actor)
            for table_name in sorted(ALL_MEMORY_TABLES):
                tbl = self.tables[table_name]
                conditions = [tbl.c.owner_id == owner_id]
                if "sensitivity_level" in tbl.c:
                    conditions.append(tbl.c.sensitivity_level.in_(allowed_levels))
                rows = conn.execute(select(tbl).where(and_(*conditions)).order_by(tbl.c.created_at)).all()
                export_payload["tables"][table_name] = [self._row_to_dict(r) for r in rows]

        self._write_audit(
            owner_id=owner_id,
            actor_id=actor.actor_id,
            action="export",
            target_table="*",
            outcome="allowed",
            metadata={"tables": list(export_payload["tables"].keys())},
        )
        return export_payload
