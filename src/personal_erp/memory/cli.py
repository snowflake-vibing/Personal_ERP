"""Minimal CLI for Functional Memory v0.1 (synthetic testing, inspection, and export)."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .models import (
    ActorContext,
    EpistemicType,
    Role,
    SensitivityLevel,
    VerificationStatus,
    WorkflowRunState,
)
from .store import MemoryStore


def _default_db_url() -> str:
    return os.environ.get("DATABASE_URL", "sqlite:///personal_erp_dev.db")


def _owner_actor(owner_id: str) -> ActorContext:
    return ActorContext(
        owner_id=owner_id,
        actor_id="cli-owner",
        role=Role.OWNER,
        max_sensitivity=SensitivityLevel.RESTRICTED,
    )


def cmd_init_db(args: argparse.Namespace) -> None:
    store = MemoryStore(args.database_url)
    store.initialize()
    print(json.dumps({"status": "initialized", "database_url": args.database_url}))


def cmd_seed_synthetic(args: argparse.Namespace) -> None:
    store = MemoryStore(args.database_url)
    store.initialize()
    owner_id = args.owner_id
    actor = _owner_actor(owner_id)

    run = store.start_workflow_run(
        actor=actor,
        owner_id=owner_id,
        workflow_id="weekly_review",
        workflow_version="0.1",
        source="synthetic_seed",
        timebox_minutes=20,
        pending_steps=["prepare_context", "reflection", "goal_review", "next_week_plan"],
        idempotency_key="seed-weekly-review-001",
    )
    store.upsert_context(
        actor=actor,
        owner_id=owner_id,
        context_key="focus_mode",
        category="work_style",
        content={"preferred_deep_work_block_minutes": 90, "note": "synthetic fixture"},
        epistemic_type=EpistemicType.USER_REPORTED,
        verification_status=VerificationStatus.VERIFIED,
        source="synthetic_seed",
        workflow_run_id=run["id"],
        idempotency_key="seed-context-focus-001",
    )
    store.upsert_goal(
        actor=actor,
        owner_id=owner_id,
        title="Synthetic Goal: Complete Weekly Review MVP baseline",
        domain="system",
        timeframe="2026-W51",
        source="synthetic_seed",
        workflow_run_id=run["id"],
        idempotency_key="seed-goal-001",
    )
    store.record_observation(
        actor=actor,
        owner_id=owner_id,
        domain="energy",
        summary="Synthetic observation: morning focus higher than late evening",
        epistemic_type=EpistemicType.OBSERVED_DATA,
        verification_status=VerificationStatus.VERIFIED,
        source="synthetic_seed",
        workflow_run_id=run["id"],
        idempotency_key="seed-obs-001",
    )
    store.record_snapshot(
        actor=actor,
        owner_id=owner_id,
        snapshot_type="wheel_of_life_synthetic",
        state_data={"health": 7, "work": 8, "learning": 8, "rest": 6},
        epistemic_type=EpistemicType.USER_REPORTED,
        verification_status=VerificationStatus.VERIFIED,
        source="synthetic_seed",
        workflow_run_id=run["id"],
        idempotency_key="seed-snap-001",
    )
    now = datetime.now(timezone.utc)
    store.record_review_result(
        actor=actor,
        owner_id=owner_id,
        workflow_run_id=run["id"],
        period_start=now - timedelta(days=7),
        period_end=now,
        summary="Synthetic Weekly Review v0.1 baseline run.",
        insights=["Timebox kept review focused."],
        next_actions=["Test checkpoint resume with second AI client."],
        missing_data_markers=["calendar_history: not connected"],
        source="synthetic_seed",
        idempotency_key="seed-review-001",
    )
    store.save_checkpoint(
        actor=actor,
        owner_id=owner_id,
        run_id=run["id"],
        expected_checkpoint_version=run["checkpoint_version"],
        status=WorkflowRunState.COMPLETED,
        completed_steps=["prepare_context", "reflection", "goal_review", "next_week_plan"],
        pending_steps=[],
    )
    print(json.dumps({"status": "seeded", "owner_id": owner_id, "workflow_run_id": run["id"]}))


def cmd_query(args: argparse.Namespace) -> None:
    store = MemoryStore(args.database_url)
    actor = ActorContext(
        owner_id=args.owner_id,
        actor_id="cli-query",
        role=Role(args.role),
        max_sensitivity=SensitivityLevel(args.max_sensitivity),
    )
    rows = store.query_memory(
        actor=actor,
        owner_id=args.owner_id,
        table_name=args.table,
        limit=args.limit,
    )
    print(json.dumps(rows, indent=2))


def cmd_export(args: argparse.Namespace) -> None:
    store = MemoryStore(args.database_url)
    try:
        actor = ActorContext(
            owner_id=args.owner_id,
            actor_id="cli-export",
            role=Role.OWNER,
            max_sensitivity=SensitivityLevel(args.max_sensitivity),
        )
        payload = store.export_owner_memory(actor=actor, owner_id=args.owner_id)
        print(json.dumps(payload, indent=2))
    finally:
        store.close()


def cmd_log_block(args: argparse.Namespace) -> None:
    store = MemoryStore(args.database_url)
    if args.database_url.startswith("sqlite"):
        store.initialize()
    try:
        actor = ActorContext(
            owner_id=args.owner_id,
            actor_id="cli-block-log",
            role=Role(args.role),
            max_sensitivity=SensitivityLevel(args.max_sensitivity),
        )
        row = store.log_work_block(
            actor=actor,
            owner_id=args.owner_id,
            output_summary=args.output,
            duration_minutes=args.duration_minutes,
            friction_note=args.friction,
            domain=args.domain,
            sensitivity_level=SensitivityLevel(args.sensitivity),
        )
        print(json.dumps(row, indent=2))
    finally:
        store.close()


def cmd_log_nutrition(args: argparse.Namespace) -> None:
    store = MemoryStore(args.database_url)
    if args.database_url.startswith("sqlite"):
        store.initialize()
    try:
        actor = ActorContext(
            owner_id=args.owner_id,
            actor_id="cli-nutrition-log",
            role=Role(args.role),
            max_sensitivity=SensitivityLevel(args.max_sensitivity),
        )
        result = store.log_daily_nutrition(
            actor=actor,
            owner_id=args.owner_id,
            log_date=args.log_date,
            meals=json.loads(args.meals_json),
            estimated_totals=json.loads(args.totals_json),
            assessment_summary=args.summary,
            uncertainty_note=args.uncertainty_note,
            sensitivity_level=SensitivityLevel(args.sensitivity),
        )
        print(json.dumps(result, indent=2))
    finally:
        store.close()


def _is_inside_git_repo(path: Path) -> bool:
    resolved = path.resolve()
    return any((parent / ".git").exists() for parent in (resolved, *resolved.parents))


def cmd_backup(args: argparse.Namespace) -> None:
    out_dir = Path(args.out_dir)
    if _is_inside_git_repo(out_dir) and not args.allow_in_repo:
        raise SystemExit(
            f"Refusing to write personal backup inside a Git repository: {out_dir.resolve()}. "
            "Choose a directory outside the repo (or pass --allow-in-repo explicitly)."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    store = MemoryStore(args.database_url)
    try:
        actor = ActorContext(
            owner_id=args.owner_id,
            actor_id="cli-backup",
            role=Role.OWNER,
            max_sensitivity=SensitivityLevel(args.max_sensitivity),
        )
        payload = store.export_owner_memory(actor=actor, owner_id=args.owner_id)
    finally:
        store.close()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_owner = "".join(c if c.isalnum() or c in "-_" else "_" for c in args.owner_id)
    target = out_dir / f"personal_erp_backup_{safe_owner}_{stamp}.json"
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    table_counts = {tbl: len(rows) for tbl, rows in payload["tables"].items()}
    print(json.dumps({"status": "backed_up", "path": str(target), "table_counts": table_counts}, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="personal-erp-memory", description="Functional Memory v0.1 CLI")
    parser.add_argument("--database-url", default=_default_db_url(), help="SQLAlchemy database URL")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-db", help="Initialize local database schema")
    p_init.set_defaults(func=cmd_init_db)

    p_seed = sub.add_parser("seed-synthetic", help="Seed synthetic Weekly Review v0.1 records")
    p_seed.add_argument("--owner-id", default="synthetic-owner-01")
    p_seed.set_defaults(func=cmd_seed_synthetic)

    p_query = sub.add_parser("query", help="Query a memory table with sensitivity clearance")
    p_query.add_argument("--owner-id", default="synthetic-owner-01")
    p_query.add_argument("--table", required=True)
    p_query.add_argument("--role", default="reader", choices=["reader", "writer", "owner"])
    p_query.add_argument("--max-sensitivity", default="internal", choices=[s.value for s in SensitivityLevel])
    p_query.add_argument("--limit", type=int, default=20)
    p_query.set_defaults(func=cmd_query)

    p_export = sub.add_parser("export", help="Export authorized owner memory as JSON")
    p_export.add_argument("--owner-id", default="synthetic-owner-01")
    p_export.add_argument("--max-sensitivity", default="sensitive", choices=[s.value for s in SensitivityLevel])
    p_export.set_defaults(func=cmd_export)

    p_block = sub.add_parser("log-block", help="Log a quick work block (output, duration, optional friction)")
    p_block.add_argument("--owner-id", default="owner-local")
    p_block.add_argument("--output", required=True)
    p_block.add_argument("--duration-minutes", type=float, required=True)
    p_block.add_argument("--friction", default=None)
    p_block.add_argument("--domain", default="work")
    p_block.add_argument("--sensitivity", default="internal", choices=[s.value for s in SensitivityLevel])
    p_block.add_argument("--role", default="writer", choices=["reader", "writer", "owner"])
    p_block.add_argument("--max-sensitivity", default="internal", choices=[s.value for s in SensitivityLevel])
    p_block.set_defaults(func=cmd_log_block)

    p_nut = sub.add_parser("log-nutrition", help="Log daily meals and AI-estimated nutrition/calories")
    p_nut.add_argument("--owner-id", default="owner-local")
    p_nut.add_argument("--log-date", required=True)
    p_nut.add_argument("--meals-json", required=True)
    p_nut.add_argument("--totals-json", required=True)
    p_nut.add_argument("--summary", required=True)
    p_nut.add_argument(
        "--uncertainty-note",
        default="AI rough estimate (~±15-20% without weighed portions)",
    )
    p_nut.add_argument("--sensitivity", default="sensitive", choices=[s.value for s in SensitivityLevel])
    p_nut.add_argument("--role", default="owner", choices=["reader", "writer", "owner"])
    p_nut.add_argument("--max-sensitivity", default="sensitive", choices=[s.value for s in SensitivityLevel])
    p_nut.set_defaults(func=cmd_log_nutrition)

    p_backup = sub.add_parser("backup", help="Write an authorized JSON backup outside any Git repository")
    p_backup.add_argument("--owner-id", default="owner-local")
    p_backup.add_argument("--out-dir", default=str(Path.home() / "Personal_ERP_Backups"))
    p_backup.add_argument("--max-sensitivity", default="restricted", choices=[s.value for s in SensitivityLevel])
    p_backup.add_argument("--allow-in-repo", action="store_true", help="Override Git repository safety check")
    p_backup.set_defaults(func=cmd_backup)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
