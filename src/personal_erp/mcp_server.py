"""Local MCP server exposing Personal ERP Functional Memory, Workflows, and ActivityWatch summary (Draft)."""

from __future__ import annotations

import os
from typing import Any, Optional

from mcp.server.mcpserver import MCPServer

from personal_erp.collectors.activitywatch import fetch_activitywatch_summary
from personal_erp.memory import (
    ActorContext,
    EpistemicType,
    MemoryStore,
    Role,
    SensitivityLevel,
    VerificationStatus,
)
from personal_erp.workflows.personal_reflection import PersonalReflectionSession
from personal_erp.workflows.weekly_review import WeeklyReviewSession


def _build_default_actor() -> ActorContext:
    return ActorContext(
        owner_id=os.environ.get("PERSONAL_ERP_OWNER_ID", "owner-local"),
        actor_id=os.environ.get("PERSONAL_ERP_ACTOR_ID", "mcp-client"),
        role=Role(os.environ.get("PERSONAL_ERP_ROLE", "writer")),
        max_sensitivity=SensitivityLevel(os.environ.get("PERSONAL_ERP_MAX_SENSITIVITY", "internal")),
    )


def _build_default_store() -> MemoryStore:
    db_url = os.environ.get("DATABASE_URL", "sqlite:///personal_erp_dev.db")
    store = MemoryStore(db_url)
    if db_url.startswith("sqlite"):
        store.initialize()
    return store


def create_mcp_server(
    store: Optional[MemoryStore] = None,
    actor: Optional[ActorContext] = None,
) -> MCPServer:
    """Create a configured MCPServer instance bound to a MemoryStore and ActorContext."""
    active_store = store if store is not None else _build_default_store()
    active_actor = actor if actor is not None else _build_default_actor()
    reflection = PersonalReflectionSession(active_store)
    weekly_review = WeeklyReviewSession(active_store)

    mcp = MCPServer(
        "personal-erp-memory",
        instructions=(
            "Narrow AI-agnostic interface to Personal ERP Functional Memory v0.1 (Draft). "
            "Respect owner-defined timeboxes, sensitivity ceilings, and epistemic distinctions."
        ),
    )

    @mcp.tool()
    def memory_query(
        table_name: str,
        workflow_run_id: Optional[str] = None,
        verification_status: Optional[str] = None,
        epistemic_type: Optional[str] = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        """Query a memory table with task-scoped limits and sensitivity filtering."""
        rows = active_store.query_memory(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            table_name=table_name,
            workflow_run_id=workflow_run_id,
            verification_status=VerificationStatus(verification_status) if verification_status else None,
            epistemic_type=EpistemicType(epistemic_type) if epistemic_type else None,
            limit=limit,
        )
        return {"table": table_name, "count": len(rows), "items": rows}

    @mcp.tool()
    def memory_log_block(
        output_summary: str,
        duration_minutes: float,
        friction_note: Optional[str] = None,
        domain: str = "work",
        sensitivity_level: str = "internal",
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Log a quick 1-line work block (output, duration in minutes, optional friction)."""
        return active_store.log_work_block(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            output_summary=output_summary,
            duration_minutes=duration_minutes,
            friction_note=friction_note,
            domain=domain,
            sensitivity_level=SensitivityLevel(sensitivity_level),
            idempotency_key=idempotency_key,
        )

    @mcp.tool()
    def memory_log_nutrition(
        log_date: str,
        meals: list[dict[str, Any]],
        estimated_totals: dict[str, Any],
        assessment_summary: str,
        uncertainty_note: str = "AI rough estimate (~±15-20% without weighed portions)",
        sensitivity_level: str = "sensitive",
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Log user-reported meals and AI-estimated calories/macros with epistemic separation."""
        return active_store.log_daily_nutrition(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            log_date=log_date,
            meals=meals,
            estimated_totals=estimated_totals,
            assessment_summary=assessment_summary,
            uncertainty_note=uncertainty_note,
            sensitivity_level=SensitivityLevel(sensitivity_level),
            idempotency_key=idempotency_key,
        )

    @mcp.tool()
    def memory_record_observation(
        domain: str,
        summary: str,
        epistemic_type: str = "user_reported",
        payload: Optional[dict[str, Any]] = None,
        verification_status: str = "unverified",
        sensitivity_level: str = "internal",
        source: str = "mcp_tool",
        workflow_run_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Record an observation with explicit epistemic type and sensitivity level."""
        return active_store.record_observation(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            domain=domain,
            summary=summary,
            payload=payload,
            epistemic_type=EpistemicType(epistemic_type),
            verification_status=VerificationStatus(verification_status),
            sensitivity_level=SensitivityLevel(sensitivity_level),
            source=source,
            workflow_run_id=workflow_run_id,
            idempotency_key=idempotency_key,
        )

    @mcp.tool()
    def memory_record_decision(
        title: str,
        context: str,
        chosen_option: str,
        rationale: str,
        options: Optional[list[str]] = None,
        expected_outcome: Optional[str] = None,
        sensitivity_level: str = "internal",
        source: str = "mcp_tool",
        workflow_run_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Record a decision log entry with rationale, options, and expected outcome."""
        return active_store.record_decision(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            title=title,
            context=context,
            chosen_option=chosen_option,
            rationale=rationale,
            options=options,
            expected_outcome=expected_outcome,
            sensitivity_level=SensitivityLevel(sensitivity_level),
            source=source,
            workflow_run_id=workflow_run_id,
            idempotency_key=idempotency_key,
        )

    @mcp.tool()
    def memory_upsert_goal(
        title: str,
        domain: str,
        timeframe: str,
        status: str = "active",
        target_metrics: Optional[dict[str, Any]] = None,
        progress_summary: Optional[dict[str, Any]] = None,
        sensitivity_level: str = "internal",
        source: str = "mcp_tool",
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Create a goal record in Functional Memory."""
        return active_store.upsert_goal(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            title=title,
            domain=domain,
            timeframe=timeframe,
            status=status,
            target_metrics=target_metrics,
            progress_summary=progress_summary,
            sensitivity_level=SensitivityLevel(sensitivity_level),
            source=source,
            idempotency_key=idempotency_key,
        )

    @mcp.tool()
    def memory_upsert_context(
        context_key: str,
        category: str,
        content: dict[str, Any],
        epistemic_type: str = "user_reported",
        verification_status: str = "verified",
        sensitivity_level: str = "internal",
        source: str = "mcp_tool",
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Create or revise a longitudinal personal_context entry (marks prior revision superseded)."""
        return active_store.upsert_context(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            context_key=context_key,
            category=category,
            content=content,
            epistemic_type=EpistemicType(epistemic_type),
            verification_status=VerificationStatus(verification_status),
            sensitivity_level=SensitivityLevel(sensitivity_level),
            source=source,
            idempotency_key=idempotency_key,
        )

    @mcp.tool()
    def memory_export() -> dict[str, Any]:
        """Export authorized owner memory records as JSON (requires owner export scope)."""
        return active_store.export_owner_memory(actor=active_actor, owner_id=active_actor.owner_id)

    @mcp.tool()
    def reflection_start(
        topic: str,
        timebox_minutes: int,
        sensitivity_level: str = "sensitive",
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Start a Personal Reflection v0.1 session with an explicit owner-defined timebox."""
        return reflection.start(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            topic=topic,
            timebox_minutes=timebox_minutes,
            sensitivity_level=SensitivityLevel(sensitivity_level),
            idempotency_key=idempotency_key,
        )

    @mcp.tool()
    def reflection_step(
        run_id: str,
        step_name: str,
        user_response: str,
        ai_inference: Optional[str] = None,
        state_snapshot: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Record an interactive Personal Reflection step and optional state snapshot."""
        return reflection.record_step(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            run_id=run_id,
            step_name=step_name,
            user_response=user_response,
            ai_inference=ai_inference,
            state_snapshot=state_snapshot,
        )

    @mcp.tool()
    def reflection_resume(run_id: str) -> dict[str, Any]:
        """Resume an in-progress Personal Reflection session from its latest checkpoint."""
        return reflection.resume(actor=active_actor, owner_id=active_actor.owner_id, run_id=run_id)

    @mcp.tool()
    def reflection_complete(
        run_id: str,
        summary: str,
        insights: Optional[list[str]] = None,
        next_actions: Optional[list[str]] = None,
        unfinished_items: Optional[list[str]] = None,
        approved_context_updates: Optional[list[dict[str, Any]]] = None,
        feedback_rating: Optional[int] = None,
        feedback_usefulness: Optional[str] = None,
        feedback_friction: Optional[str] = None,
    ) -> dict[str, Any]:
        """Complete Personal Reflection, separate user/AI records, and optionally record feedback."""
        return reflection.complete(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            run_id=run_id,
            summary=summary,
            insights=insights,
            next_actions=next_actions,
            unfinished_items=unfinished_items,
            approved_context_updates=approved_context_updates,
            feedback_rating=feedback_rating,
            feedback_usefulness=feedback_usefulness,
            feedback_friction=feedback_friction,
        )

    @mcp.tool()
    def weekly_review_start(
        timebox_minutes: int,
        period_days: int = 7,
        sensitivity_level: str = "sensitive",
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Start a Weekly Review v0.1 session with an explicit owner-defined timebox."""
        return weekly_review.start(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            timebox_minutes=timebox_minutes,
            period_days=period_days,
            sensitivity_level=SensitivityLevel(sensitivity_level),
            idempotency_key=idempotency_key,
        )

    @mcp.tool()
    def weekly_review_step(
        run_id: str,
        step_name: str,
        user_response: str,
        ai_inference: Optional[str] = None,
        state_snapshot: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Record an interactive Weekly Review step and optional state snapshot."""
        return weekly_review.record_step(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            run_id=run_id,
            step_name=step_name,
            user_response=user_response,
            ai_inference=ai_inference,
            state_snapshot=state_snapshot,
        )

    @mcp.tool()
    def weekly_review_resume(run_id: str) -> dict[str, Any]:
        """Resume an in-progress Weekly Review session from its latest checkpoint."""
        return weekly_review.resume(actor=active_actor, owner_id=active_actor.owner_id, run_id=run_id)

    @mcp.tool()
    def weekly_review_complete(
        run_id: str,
        summary: str,
        insights: Optional[list[str]] = None,
        next_actions: Optional[list[str]] = None,
        unfinished_items: Optional[list[str]] = None,
        missing_data_markers: Optional[list[str]] = None,
        feedback_rating: Optional[int] = None,
        feedback_usefulness: Optional[str] = None,
        feedback_friction: Optional[str] = None,
    ) -> dict[str, Any]:
        """Complete Weekly Review, persist observations/review_results, and optionally record feedback."""
        return weekly_review.complete(
            actor=active_actor,
            owner_id=active_actor.owner_id,
            run_id=run_id,
            summary=summary,
            insights=insights,
            next_actions=next_actions,
            unfinished_items=unfinished_items,
            missing_data_markers=missing_data_markers,
            feedback_rating=feedback_rating,
            feedback_usefulness=feedback_usefulness,
            feedback_friction=feedback_friction,
        )

    @mcp.tool()
    def activitywatch_summarize(
        hours: float = 12.0,
        include_titles: bool = False,
        top_n: int = 10,
    ) -> dict[str, Any]:
        """Read-only summary of local ActivityWatch active/AFK time and top apps (no DB write)."""
        return fetch_activitywatch_summary(hours=hours, include_titles=include_titles, top_n=top_n)

    return mcp


def main() -> None:
    store = _build_default_store()
    actor = _build_default_actor()
    server = create_mcp_server(store=store, actor=actor)
    try:
        server.run(transport="stdio")
    finally:
        store.close()


if __name__ == "__main__":
    main()
