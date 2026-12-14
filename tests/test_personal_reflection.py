"""Synthetic acceptance tests for Personal Reflection v0.1 workflow (Draft)."""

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
from personal_erp.workflows import PersonalReflectionSession  # noqa: E402


class PersonalReflectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db_url = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
        self.store = MemoryStore(self.db_url)
        if self.db_url.startswith("sqlite"):
            self.store.initialize()
        self.session = PersonalReflectionSession(self.store)
        self.owner_id = f"synthetic-reflect-owner-{uuid.uuid4().hex[:8]}"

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
        self.internal_reader = ActorContext(
            owner_id=self.owner_id,
            actor_id="ai-internal-reader",
            role=Role.READER,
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
        for invalid in (None, 0, -5):
            with self.subTest(timebox=invalid):
                with self.assertRaises(ValueError):
                    self.session.start(
                        actor=self.owner_actor,
                        owner_id=self.owner_id,
                        topic="End-of-day check-in",
                        timebox_minutes=invalid,
                    )

    def test_full_reflection_lifecycle_checkpoint_and_cross_ai_resume(self) -> None:
        started = self.session.start(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            topic="Synthetic afternoon energy dip",
            timebox_minutes=15,
        )
        run = started["run"]
        self.assertEqual(run["workflow_id"], "personal_reflection")
        self.assertEqual(run["status"], "Awaiting Human Input")
        self.assertEqual(run["timebox_minutes"], 15)

        step1 = self.session.record_step(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            run_id=run["id"],
            step_name="describe_and_feel",
            user_response="Felt scattered after back-to-back meetings.",
            state_snapshot={"energy": 4, "mood": "tired", "stress": 6},
        )
        self.assertIsNotNone(step1["snapshot"])
        self.assertIn("describe_and_feel", step1["run"]["completed_steps"])

        step2 = self.session.record_step(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            run_id=run["id"],
            step_name="evaluate_and_analyze",
            user_response="No buffer between calls caused context-switching fatigue.",
            ai_inference="Hypothesis: 10-minute recovery buffers may reduce afternoon drop.",
        )
        self.assertIn("evaluate_and_analyze", step2["run"]["completed_steps"])

        # Re-recording an already completed step must fail rather than duplicate
        with self.assertRaises(ConflictError):
            self.session.record_step(
                actor=self.owner_actor,
                owner_id=self.owner_id,
                run_id=run["id"],
                step_name="describe_and_feel",
                user_response="Duplicate attempt",
            )

        # Second AI resumes from checkpoint
        resumed = self.session.resume(self.second_ai_actor, self.owner_id, run["id"])
        self.assertEqual(resumed["next_step"], "conclude_and_action")

        completed = self.session.complete(
            actor=self.second_ai_actor,
            owner_id=self.owner_id,
            run_id=run["id"],
            summary="Identified back-to-back call fatigue; experiment with 10m buffer.",
            insights=["Afternoon dip followed 3 unbuffered meetings."],
            next_actions=["Block 10m buffer after long calls tomorrow."],
            feedback_rating=5,
            feedback_usefulness="Concise and calming",
        )
        self.assertEqual(completed["run"]["status"], "Completed")
        self.assertEqual(completed["review_result"]["review_type"], "personal_reflection")
        self.assertIn("skipped_step:conclude_and_action", completed["review_result"]["unfinished_items"])
        self.assertIsNotNone(completed["feedback"])

        obs = self.store.query_memory(self.owner_actor, self.owner_id, "observations")
        epistemic_types = {r["epistemic_type"] for r in obs}
        self.assertEqual(epistemic_types, {"user_reported", "ai_inference"})

        snaps = self.store.query_memory(self.owner_actor, self.owner_id, "state_snapshots")
        self.assertEqual(len(snaps), 1)
        self.assertEqual(snaps[0]["state_data"]["energy"], 4)

    def test_default_sensitive_clearance_enforced(self) -> None:
        with self.assertRaises(PermissionDeniedError):
            self.session.start(
                actor=self.internal_writer,
                owner_id=self.owner_id,
                topic="Private emotional check-in",
                timebox_minutes=10,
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

        started = self.session.start(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            topic="Sensitive reflection",
            timebox_minutes=10,
        )
        self.session.complete(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            run_id=started["run"]["id"],
            summary="Sensitive summary",
            insights=["Sensitive insight"],
        )

        # INTERNAL reader cannot see SENSITIVE reflection records
        self.assertEqual(
            len(self.store.query_memory(self.internal_reader, self.owner_id, "observations")),
            0,
        )
        self.assertEqual(
            len(self.store.query_memory(self.internal_reader, self.owner_id, "review_results")),
            0,
        )

    def test_context_only_updated_when_explicitly_approved(self) -> None:
        run1 = self.session.start(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            topic="Check-in without profile change",
            timebox_minutes=5,
        )["run"]
        res1 = self.session.complete(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            run_id=run1["id"],
            summary="No profile update approved.",
        )
        self.assertEqual(res1["context_updates"], [])
        self.assertEqual(
            len(self.store.query_memory(self.owner_actor, self.owner_id, "personal_context")),
            0,
        )

        run2 = self.session.start(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            topic="Check-in with approved profile update",
            timebox_minutes=10,
        )["run"]
        res2 = self.session.complete(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            run_id=run2["id"],
            summary="Owner approved updating recovery preference.",
            approved_context_updates=[
                {
                    "context_key": "meeting_buffer_preference",
                    "category": "energy_management",
                    "content": {"buffer_minutes": 10},
                }
            ],
        )
        self.assertEqual(len(res2["context_updates"]), 1)
        ctx = self.store.query_memory(self.owner_actor, self.owner_id, "personal_context")
        self.assertEqual(len(ctx), 1)
        self.assertEqual(ctx[0]["verification_status"], "verified")

    def test_cli_reflection_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "reflection_smoke.db"
            db_url = f"sqlite:///{db_path.as_posix()}"
            env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
            base_cmd = [
                sys.executable,
                "-m",
                "personal_erp.workflows.personal_reflection",
                "--database-url",
                db_url,
            ]

            start_proc = subprocess.run(
                base_cmd
                + [
                    "start",
                    "--owner-id",
                    "cli-reflect-owner",
                    "--topic",
                    "CLI smoke reflection",
                    "--timebox-minutes",
                    "10",
                ],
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
                    "cli-reflect-owner",
                    "--run-id",
                    run_id,
                    "--step-name",
                    "describe_and_feel",
                    "--user-response",
                    "Calm and focused after completing prototype.",
                    "--snapshot-json",
                    '{"energy": 8, "mood": "calm"}',
                ],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )

            resume_proc = subprocess.run(
                base_cmd
                + [
                    "resume",
                    "--owner-id",
                    "cli-reflect-owner",
                    "--run-id",
                    run_id,
                ],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(json.loads(resume_proc.stdout)["next_step"], "evaluate_and_analyze")

            complete_proc = subprocess.run(
                base_cmd
                + [
                    "complete",
                    "--owner-id",
                    "cli-reflect-owner",
                    "--run-id",
                    run_id,
                    "--summary",
                    "Good momentum in short timebox.",
                    "--insight",
                    "Clear scope keeps cognitive load low.",
                    "--feedback-rating",
                    "5",
                ],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            completed = json.loads(complete_proc.stdout)
            self.assertEqual(completed["run"]["status"], "Completed")
            self.assertEqual(completed["review_result"]["review_type"], "personal_reflection")


if __name__ == "__main__":
    unittest.main()
