"""Personal Reflection v0.1 workflow orchestrator and CLI (Draft / Experimental)."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from typing import Any, Optional

from personal_erp.memory import (
    ActorContext,
    ConflictError,
    EpistemicType,
    MemoryStore,
    Role,
    SensitivityLevel,
    VerificationStatus,
    WorkflowRunState,
)

WORKFLOW_ID = "personal_reflection"
WORKFLOW_VERSION = "0.1"
STEPS = [
    "frame_and_timebox",
    "load_minimal_context",
    "describe_and_feel",
    "evaluate_and_analyze",
    "conclude_and_action",
    "consolidate_memory",
    "collect_feedback",
]
MANDATORY_STEPS = ["frame_and_timebox", "consolidate_memory", "collect_feedback"]
INTERACTIVE_STEPS = {"describe_and_feel", "evaluate_and_analyze", "conclude_and_action"}


def _parse_iso_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class PersonalReflectionSession:
    """Orchestrates Personal Reflection v0.1 over MemoryStore with checkpoints and epistemic separation."""

    def __init__(self, store: MemoryStore) -> None:
        self.store = store

    def start(
        self,
        actor: ActorContext,
        owner_id: str,
        topic: str,
        timebox_minutes: Optional[int],
        source: str = "personal_reflection_v0_1",
        sensitivity_level: SensitivityLevel = SensitivityLevel.SENSITIVE,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Start a Personal Reflection run with an explicit owner-defined timebox."""
        if not isinstance(timebox_minutes, int) or isinstance(timebox_minutes, bool) or timebox_minutes <= 0:
            raise ValueError("Owner-defined timebox_minutes (> 0) is required; no default duration.")

        self.store._authorize(
            actor=actor,
            target_owner_id=owner_id,
            required_scope="workflow:run",
            action="write",
            target_table="workflow_runs",
            sensitivity=sensitivity_level,
        )

        run = self.store.start_workflow_run(
            actor=actor,
            owner_id=owner_id,
            workflow_id=WORKFLOW_ID,
            workflow_version=WORKFLOW_VERSION,
            source=source,
            timebox_minutes=timebox_minutes,
            inputs={"topic": topic, "sensitivity_level": sensitivity_level.value},
            pending_steps=list(STEPS),
            idempotency_key=idempotency_key,
        )

        personal_context = self.store.query_memory(
            actor=actor,
            owner_id=owner_id,
            table_name="personal_context",
            limit=5,
        )
        prior_reviews = self.store.query_memory(
            actor=actor,
            owner_id=owner_id,
            table_name="review_results",
            limit=5,
        )

        updated_run = self.store.save_checkpoint(
            actor=actor,
            owner_id=owner_id,
            run_id=run["id"],
            expected_checkpoint_version=run["checkpoint_version"],
            status=WorkflowRunState.AWAITING_HUMAN_INPUT,
            completed_steps=["frame_and_timebox", "load_minimal_context"],
            pending_steps=list(STEPS[2:]),
            intermediate_results={
                "context_loaded": {
                    "personal_context_count": len(personal_context),
                    "prior_reviews_count": len(prior_reviews),
                }
            },
        )
        return {
            "run": updated_run,
            "context": {
                "personal_context": personal_context,
                "prior_reviews": prior_reviews,
            },
        }

    def record_step(
        self,
        actor: ActorContext,
        owner_id: str,
        run_id: str,
        step_name: str,
        user_response: str,
        ai_inference: Optional[str] = None,
        state_snapshot: Optional[dict[str, Any]] = None,
        snapshot_type: str = "reflection_state",
        source: str = "personal_reflection_v0_1",
    ) -> dict[str, Any]:
        """Record one interactive reflection step and optionally capture a state snapshot."""
        if step_name not in INTERACTIVE_STEPS:
            raise ValueError(f"Unsupported interactive step '{step_name}'. Must be one of {sorted(INTERACTIVE_STEPS)}.")

        run = self.store.resume_workflow_run(actor=actor, owner_id=owner_id, run_id=run_id)
        sensitivity = SensitivityLevel(run["inputs"].get("sensitivity_level", SensitivityLevel.SENSITIVE.value))

        self.store._authorize(
            actor=actor,
            target_owner_id=owner_id,
            required_scope="memory:write",
            action="write",
            target_table="observations",
            sensitivity=sensitivity,
            target_id=run_id,
        )

        if step_name in run["completed_steps"]:
            raise ConflictError(f"Step '{step_name}' already completed.")

        snapshot_row = None
        if state_snapshot is not None:
            snapshot_row = self.store.record_snapshot(
                actor=actor,
                owner_id=owner_id,
                snapshot_type=snapshot_type,
                state_data=state_snapshot,
                epistemic_type=EpistemicType.USER_REPORTED,
                verification_status=VerificationStatus.VERIFIED,
                sensitivity_level=sensitivity,
                source=source,
                workflow_run_id=run_id,
                idempotency_key=f"{run_id}:{step_name}:snapshot",
            )

        intermediate = dict(run["intermediate_results"])
        intermediate[step_name] = {
            "user_reported": user_response,
            "ai_inference": ai_inference,
        }
        completed = list(run["completed_steps"]) + [step_name]
        pending = [s for s in run["pending_steps"] if s != step_name]

        updated_run = self.store.save_checkpoint(
            actor=actor,
            owner_id=owner_id,
            run_id=run_id,
            expected_checkpoint_version=run["checkpoint_version"],
            status=WorkflowRunState.AWAITING_HUMAN_INPUT,
            completed_steps=completed,
            pending_steps=pending,
            intermediate_results=intermediate,
        )
        return {"run": updated_run, "snapshot": snapshot_row}

    def resume(self, actor: ActorContext, owner_id: str, run_id: str) -> dict[str, Any]:
        """Resume an in-progress Personal Reflection run from its latest checkpoint."""
        run = self.store.resume_workflow_run(actor=actor, owner_id=owner_id, run_id=run_id)
        next_step = run["pending_steps"][0] if run["pending_steps"] else None
        return {"run": run, "next_step": next_step}

    def complete(
        self,
        actor: ActorContext,
        owner_id: str,
        run_id: str,
        summary: str,
        insights: Optional[list[str]] = None,
        next_actions: Optional[list[str]] = None,
        unfinished_items: Optional[list[str]] = None,
        missing_data_markers: Optional[list[str]] = None,
        approved_context_updates: Optional[list[dict[str, Any]]] = None,
        feedback_rating: Optional[int] = None,
        feedback_usefulness: Optional[str] = None,
        feedback_friction: Optional[str] = None,
        source: str = "personal_reflection_v0_1",
    ) -> dict[str, Any]:
        """Consolidate authorized reflection records, optional approved context updates, and feedback."""
        run = self.store.resume_workflow_run(actor=actor, owner_id=owner_id, run_id=run_id)
        sensitivity = SensitivityLevel(run["inputs"].get("sensitivity_level", SensitivityLevel.SENSITIVE.value))

        user_steps = {
            step: data.get("user_reported")
            for step, data in run["intermediate_results"].items()
            if step in INTERACTIVE_STEPS and isinstance(data, dict)
        }
        self.store.record_observation(
            actor=actor,
            owner_id=owner_id,
            domain="personal_reflection",
            summary=f"User reflection: {run['inputs'].get('topic', 'check-in')}",
            payload={"topic": run["inputs"].get("topic"), "steps": user_steps},
            epistemic_type=EpistemicType.USER_REPORTED,
            verification_status=VerificationStatus.VERIFIED,
            sensitivity_level=sensitivity,
            source=source,
            workflow_run_id=run_id,
            idempotency_key=f"{run_id}:user_reflection",
        )

        clean_insights = list(insights or [])
        if clean_insights:
            self.store.record_observation(
                actor=actor,
                owner_id=owner_id,
                domain="personal_reflection",
                summary=f"AI reflection insights: {run['inputs'].get('topic', 'check-in')}",
                payload={"insights": clean_insights},
                epistemic_type=EpistemicType.AI_INFERENCE,
                verification_status=VerificationStatus.UNVERIFIED,
                sensitivity_level=sensitivity,
                source=source,
                workflow_run_id=run_id,
                idempotency_key=f"{run_id}:ai_insights",
            )

        skipped_interactive = [s for s in run["pending_steps"] if s in INTERACTIVE_STEPS]
        combined_unfinished = list(unfinished_items or [])
        for step in skipped_interactive:
            marker = f"skipped_step:{step}"
            if marker not in combined_unfinished:
                combined_unfinished.append(marker)

        period_start = _parse_iso_dt(run["started_at"])
        period_end = datetime.now(timezone.utc)
        review_result = self.store.record_review_result(
            actor=actor,
            owner_id=owner_id,
            workflow_run_id=run_id,
            review_type=WORKFLOW_ID,
            period_start=period_start,
            period_end=period_end,
            summary=summary,
            insights=clean_insights,
            next_actions=list(next_actions or []),
            unfinished_items=combined_unfinished,
            missing_data_markers=list(missing_data_markers or []),
            epistemic_type=EpistemicType.AI_INFERENCE,
            verification_status=VerificationStatus.UNVERIFIED,
            sensitivity_level=sensitivity,
            source=source,
            idempotency_key=f"{run_id}:result",
        )

        context_updates: list[dict[str, Any]] = []
        for item in approved_context_updates or []:
            ctx = self.store.upsert_context(
                actor=actor,
                owner_id=owner_id,
                context_key=item["context_key"],
                category=item["category"],
                content=item["content"],
                epistemic_type=EpistemicType.USER_REPORTED,
                verification_status=VerificationStatus.VERIFIED,
                sensitivity_level=sensitivity,
                source=source,
                workflow_run_id=run_id,
                idempotency_key=f"{run_id}:ctx:{item['context_key']}",
            )
            context_updates.append(ctx)

        feedback_row = None
        if feedback_rating is not None or feedback_usefulness is not None or feedback_friction is not None:
            feedback_row = self.store.record_feedback(
                actor=actor,
                owner_id=owner_id,
                workflow_run_id=run_id,
                rating=feedback_rating,
                usefulness=feedback_usefulness,
                friction_notes=feedback_friction,
                sensitivity_level=sensitivity,
                source="owner_feedback",
                idempotency_key=f"{run_id}:feedback",
            )

        completed = list(run["completed_steps"])
        for step in ("consolidate_memory", "collect_feedback"):
            if step not in completed:
                completed.append(step)

        final_run = self.store.save_checkpoint(
            actor=actor,
            owner_id=owner_id,
            run_id=run_id,
            expected_checkpoint_version=run["checkpoint_version"],
            status=WorkflowRunState.COMPLETED,
            completed_steps=completed,
            pending_steps=[],
        )
        return {
            "run": final_run,
            "review_result": review_result,
            "context_updates": context_updates,
            "feedback": feedback_row,
        }


def _default_db_url() -> str:
    return os.environ.get("DATABASE_URL", "sqlite:///personal_erp_dev.db")


def _build_actor(args: argparse.Namespace) -> ActorContext:
    return ActorContext(
        owner_id=args.owner_id,
        actor_id=args.actor_id,
        role=Role(args.role),
        max_sensitivity=SensitivityLevel(args.max_sensitivity),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="personal-erp-reflection",
        description="Personal Reflection v0.1 (Draft) CLI",
    )
    parser.add_argument("--database-url", default=_default_db_url(), help="SQLAlchemy database URL")
    parser.add_argument("--role", default="owner", choices=[r.value for r in Role])
    parser.add_argument(
        "--max-sensitivity",
        default="sensitive",
        choices=[s.value for s in SensitivityLevel],
    )
    parser.add_argument("--actor-id", default="cli-reflection")
    sub = parser.add_subparsers(dest="command", required=True)

    p_start = sub.add_parser("start", help="Start a Personal Reflection run")
    p_start.add_argument("--owner-id", required=True)
    p_start.add_argument("--topic", required=True)
    p_start.add_argument("--timebox-minutes", type=int, required=True)
    p_start.add_argument("--sensitivity", default="sensitive", choices=[s.value for s in SensitivityLevel])

    p_step = sub.add_parser("step", help="Record an interactive reflection step")
    p_step.add_argument("--owner-id", required=True)
    p_step.add_argument("--run-id", required=True)
    p_step.add_argument("--step-name", required=True, choices=sorted(INTERACTIVE_STEPS))
    p_step.add_argument("--user-response", required=True)
    p_step.add_argument("--ai-inference", default=None)
    p_step.add_argument("--snapshot-json", default=None, help="Optional JSON object for state_snapshots")

    p_resume = sub.add_parser("resume", help="Resume a Personal Reflection run")
    p_resume.add_argument("--owner-id", required=True)
    p_resume.add_argument("--run-id", required=True)

    p_complete = sub.add_parser("complete", help="Consolidate memory and complete reflection run")
    p_complete.add_argument("--owner-id", required=True)
    p_complete.add_argument("--run-id", required=True)
    p_complete.add_argument("--summary", required=True)
    p_complete.add_argument("--insight", action="append", default=[])
    p_complete.add_argument("--next-action", action="append", default=[])
    p_complete.add_argument("--feedback-rating", type=int, default=None)
    p_complete.add_argument("--feedback-usefulness", default=None)
    p_complete.add_argument("--feedback-friction", default=None)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    store = MemoryStore(args.database_url)
    if args.database_url.startswith("sqlite"):
        store.initialize()
    session = PersonalReflectionSession(store)
    actor = _build_actor(args)
    try:
        if args.command == "start":
            out = session.start(
                actor=actor,
                owner_id=args.owner_id,
                topic=args.topic,
                timebox_minutes=args.timebox_minutes,
                sensitivity_level=SensitivityLevel(args.sensitivity),
            )
        elif args.command == "step":
            snapshot = json.loads(args.snapshot_json) if args.snapshot_json else None
            out = session.record_step(
                actor=actor,
                owner_id=args.owner_id,
                run_id=args.run_id,
                step_name=args.step_name,
                user_response=args.user_response,
                ai_inference=args.ai_inference,
                state_snapshot=snapshot,
            )
        elif args.command == "resume":
            out = session.resume(actor=actor, owner_id=args.owner_id, run_id=args.run_id)
        else:
            out = session.complete(
                actor=actor,
                owner_id=args.owner_id,
                run_id=args.run_id,
                summary=args.summary,
                insights=args.insight,
                next_actions=args.next_action,
                feedback_rating=args.feedback_rating,
                feedback_usefulness=args.feedback_usefulness,
                feedback_friction=args.feedback_friction,
            )
        print(json.dumps(out, indent=2))
    finally:
        store.close()


if __name__ == "__main__":
    main()
