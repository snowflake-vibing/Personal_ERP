"""Synthetic acceptance tests for Weekly Review v0.1 workflow (Draft)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from sqlalchemy import delete, select

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from personal_erp.memory import (  # noqa: E402
    ActorContext,
    ConflictError,
    MemoryStore,
    PermissionDeniedError,
    Role,
    SensitivityLevel,
)
from personal_erp.workflows.weekly_review import WeeklyReviewSession  # noqa: E402


class WeeklyReviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db_url = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
        self.store = MemoryStore(self.db_url)
        if self.db_url.startswith("sqlite"):
            self.store.initialize()
        self.session = WeeklyReviewSession(self.store)
        self.owner_id = f"synthetic-weekly-owner-{uuid.uuid4().hex[:8]}"

        self.owner_actor = ActorContext(
            owner_id=self.owner_id,
            actor_id="ai-alpha",
            role=Role.OWNER,
            max_sensitivity=SensitivityLevel.RESTRICTED,
        )
        self.second_ai_actor = ActorContext(
            owner_id=self.owner_id,
            actor_id="ai-beta",
            role=Role.OWNER,
            max_sensitivity=SensitivityLevel.SENSITIVE,
        )
        self.internal_writer = ActorContext(
            owner_id=self.owner_id,
            actor_id="ai-internal-writer",
            role=Role.WRITER,
            max_sensitivity=SensitivityLevel.INTERNAL,
        )

    def tearDown(self) -> None:
        if not self.db_url.startswith("sqlite"):
            cleanup_order = [
                "feedback",
                "review_results",
                "decision_logs",
                "state_snapshots",
                "event_logs",
                "observations",
                "goals",
                "personal_context",
                "workflow_runs",
                "audit_logs",
            ]
            with self.store.engine.begin() as conn:
                for table_name in cleanup_order:
                    tbl = self.store.tables[table_name]
                    conn.execute(delete(tbl).where(tbl.c.owner_id == self.owner_id))
        self.store.close()

    def test_requires_owner_defined_timebox(self) -> None:
        for invalid in (None, 0, -10):
            with self.subTest(timebox=invalid):
                with self.assertRaises(ValueError):
                    self.session.start(
                        actor=self.owner_actor,
                        owner_id=self.owner_id,
                        timebox_minutes=invalid,
                    )

    def test_full_weekly_review_lifecycle_context_loading_and_resume(self) -> None:
        self.store.upsert_goal(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            title="Synthetic Goal: Validate Weekly Review v0.1",
            domain="system",
            timeframe="2026-W51",
            source="synthetic_seed",
        )
        self.store.log_work_block(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            output_summary="Built MCP and Weekly Review orchestrator",
            duration_minutes=45,
        )

        started = self.session.start(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            timebox_minutes=20,
            period_days=7,
        )
        run = started["run"]
        self.assertEqual(run["workflow_id"], "weekly_review")
        self.assertEqual(run["status"], "Awaiting Human Input")
        self.assertEqual(len(started["context"]["goals"]), 1)
        self.assertEqual(len(started["context"]["observations"]), 1)
        self.assertIn("calendar_history: not connected", started["missing_data_markers"])
        self.assertIn("task_history: not connected", started["missing_data_markers"])

        step1 = self.session.record_step(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            run_id=run["id"],
            step_name="guided_reflection",
            user_response="Steady progress across the week with minor afternoon friction.",
            state_snapshot={"wheel_of_life": {"work": 8, "health": 7, "rest": 6}},
        )
        self.assertIsNotNone(step1["snapshot"])

        with self.assertRaises(ConflictError):
            self.session.record_step(
                actor=self.owner_actor,
                owner_id=self.owner_id,
                run_id=run["id"],
                step_name="guided_reflection",
                user_response="Duplicate step",
            )

        resumed = self.session.resume(self.second_ai_actor, self.owner_id, run["id"])
        self.assertEqual(resumed["next_step"], "goal_and_performance")

        completed = self.session.complete(
            actor=self.second_ai_actor,
            owner_id=self.owner_id,
            run_id=run["id"],
            summary="Weekly Review completed within 20m timebox.",
            insights=["Quick block logs gave concrete evidence of output vs time."],
            next_actions=["Run 2 block logs/day next week."],
            feedback_rating=4,
            feedback_usefulness="Clear structure",
        )
        self.assertEqual(completed["run"]["status"], "Completed")
        self.assertEqual(completed["review_result"]["review_type"], "weekly_review")
        self.assertIn("skipped_step:goal_and_performance", completed["review_result"]["unfinished_items"])
        self.assertIn("calendar_history: not connected", completed["review_result"]["missing_data_markers"])
        self.assertIsNotNone(completed["feedback"])

    def test_default_sensitive_clearance_enforced(self) -> None:
        with self.assertRaises(PermissionDeniedError):
            self.session.start(
                actor=self.internal_writer,
                owner_id=self.owner_id,
                timebox_minutes=15,
            )

        audit_tbl = self.store.tables["audit_logs"]
        with self.store.engine.begin() as conn:
            denied = conn.execute(
                select(audit_tbl).where(
                    audit_tbl.c.owner_id == self.owner_id,
                    audit_tbl.c.outcome == "denied",
                )
            ).all()
        self.assertGreaterEqual(len(denied), 1)

    def test_cli_weekly_review_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "weekly_smoke.db"
            db_url = f"sqlite:///{db_path.as_posix()}"
            env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
            base_cmd = [
                sys.executable,
                "-m",
                "personal_erp.workflows.weekly_review",
                "--database-url",
                db_url,
            ]

            start_proc = subprocess.run(
                base_cmd + ["start", "--owner-id", "cli-weekly-owner", "--timebox-minutes", "15"],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            run_id = json.loads(start_proc.stdout)["run"]["id"]

            subprocess.run(
                base_cmd
                + [
                    "step",
                    "--owner-id",
                    "cli-weekly-owner",
                    "--run-id",
                    run_id,
                    "--step-name",
                    "guided_reflection",
                    "--user-response",
                    "Good weekly focus.",
                ],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )

            resume_proc = subprocess.run(
                base_cmd + ["resume", "--owner-id", "cli-weekly-owner", "--run-id", run_id],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(json.loads(resume_proc.stdout)["next_step"], "goal_and_performance")

            complete_proc = subprocess.run(
                base_cmd
                + [
                    "complete",
                    "--owner-id",
                    "cli-weekly-owner",
                    "--run-id",
                    run_id,
                    "--summary",
                    "CLI weekly review smoke complete.",
                    "--insight",
                    "Consistent pace.",
                    "--feedback-rating",
                    "4",
                ],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            completed = json.loads(complete_proc.stdout)
            self.assertEqual(completed["run"]["status"], "Completed")
            self.assertEqual(completed["review_result"]["review_type"], "weekly_review")


if __name__ == "__main__":
    unittest.main()
