"""Synthetic acceptance tests for Functional Memory v0.1 (Draft)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, select

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from personal_erp.memory import (  # noqa: E402
    ActorContext,
    ConflictError,
    EpistemicType,
    MemoryStore,
    PermissionDeniedError,
    Role,
    SensitivityLevel,
    VerificationStatus,
    WorkflowRunState,
)


class FunctionalMemoryAcceptanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db_url = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
        self.store = MemoryStore(self.db_url)
        if self.db_url.startswith("sqlite"):
            self.store.initialize()
        self.owner_id = f"synthetic-owner-1-{uuid.uuid4().hex[:8]}"
        self.other_owner_id = f"synthetic-owner-2-{uuid.uuid4().hex[:8]}"
        self.owner_actor = ActorContext(
            owner_id=self.owner_id,
            actor_id="ai-agent-alpha",
            role=Role.OWNER,
            max_sensitivity=SensitivityLevel.RESTRICTED,
        )
        self.writer_actor = ActorContext(
            owner_id=self.owner_id,
            actor_id="ai-agent-beta",
            role=Role.WRITER,
            max_sensitivity=SensitivityLevel.INTERNAL,
        )
        self.reader_actor = ActorContext(
            owner_id=self.owner_id,
            actor_id="ai-reader",
            role=Role.READER,
            max_sensitivity=SensitivityLevel.INTERNAL,
        )

    def tearDown(self) -> None:
        if not self.db_url.startswith("sqlite"):
            owners = [self.owner_id, self.other_owner_id]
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
                    conn.execute(delete(tbl).where(tbl.c.owner_id.in_(owners)))
        self.store.close()

    def test_authorized_crud_and_epistemic_metadata_preserved(self) -> None:
        obs = self.store.record_observation(
            actor=self.writer_actor,
            owner_id=self.owner_id,
            domain="focus",
            summary="Synthetic 90m deep work block completed",
            payload={"duration_minutes": 90},
            epistemic_type=EpistemicType.OBSERVED_DATA,
            verification_status=VerificationStatus.VERIFIED,
            sensitivity_level=SensitivityLevel.INTERNAL,
            source="synthetic_tracker",
            evidence_refs=["ev-001"],
        )
        self.assertEqual(obs["epistemic_type"], "observed_data")
        self.assertEqual(obs["verification_status"], "verified")
        self.assertEqual(obs["source"], "synthetic_tracker")
        self.assertEqual(obs["evidence_refs"], ["ev-001"])

        ev = self.store.record_event(
            actor=self.writer_actor,
            owner_id=self.owner_id,
            event_type="task_completed",
            source="synthetic_cli",
            payload={"task": "draft_schema"},
        )
        self.assertEqual(ev["event_type"], "task_completed")

        snap = self.store.record_snapshot(
            actor=self.writer_actor,
            owner_id=self.owner_id,
            snapshot_type="wheel_of_life",
            state_data={"health": 7, "career": 8},
            epistemic_type=EpistemicType.USER_REPORTED,
            source="weekly_review_v0_1",
        )
        self.assertEqual(snap["state_data"]["career"], 8)

        dec = self.store.record_decision(
            actor=self.writer_actor,
            owner_id=self.owner_id,
            title="Use SQLite+PostgreSQL dual compatibility for v0.1",
            context="Local dev without running Postgres daemon",
            options=["SQLite only", "Postgres DDL + SQLAlchemy"],
            chosen_option="Postgres DDL + SQLAlchemy",
            rationale="Enables immediate local tests and clean Postgres migration",
            source="ai_session",
        )
        self.assertEqual(dec["chosen_option"], "Postgres DDL + SQLAlchemy")

        fb = self.store.record_feedback(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            rating=5,
            usefulness="High",
            friction_notes="None in synthetic test",
        )
        self.assertEqual(fb["rating"], 5)

        rows = self.store.query_memory(self.reader_actor, self.owner_id, "observations")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], obs["id"])

    def test_unauthorized_access_denied_and_audited(self) -> None:
        # Cross-owner write denied
        with self.assertRaises(PermissionDeniedError):
            self.store.record_observation(
                actor=self.owner_actor,
                owner_id=self.other_owner_id,
                domain="focus",
                summary="Should fail",
                epistemic_type=EpistemicType.USER_REPORTED,
                source="test",
            )

        # Reader write denied
        with self.assertRaises(PermissionDeniedError):
            self.store.record_observation(
                actor=self.reader_actor,
                owner_id=self.owner_id,
                domain="focus",
                summary="Reader cannot write",
                epistemic_type=EpistemicType.USER_REPORTED,
                source="test",
            )

        # Writer sensitivity ceiling enforced
        with self.assertRaises(PermissionDeniedError):
            self.store.record_observation(
                actor=self.writer_actor,
                owner_id=self.owner_id,
                domain="health",
                summary="Sensitive record above writer clearance",
                epistemic_type=EpistemicType.USER_REPORTED,
                sensitivity_level=SensitivityLevel.SENSITIVE,
                source="test",
            )

        # Sensitive record written by owner is hidden from reader with INTERNAL clearance
        self.store.record_observation(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            domain="health",
            summary="Sensitive owner-only observation",
            epistemic_type=EpistemicType.USER_REPORTED,
            sensitivity_level=SensitivityLevel.SENSITIVE,
            source="test",
        )
        reader_rows = self.store.query_memory(self.reader_actor, self.owner_id, "observations")
        self.assertEqual(len(reader_rows), 0)

        # Verify audit_logs recorded denials for this test's owners
        audit_tbl = self.store.tables["audit_logs"]
        with self.store.engine.begin() as conn:
            denied = conn.execute(
                select(audit_tbl).where(
                    audit_tbl.c.outcome == "denied",
                    audit_tbl.c.owner_id.in_([self.owner_id, self.other_owner_id]),
                )
            ).all()
        self.assertGreaterEqual(len(denied), 3)

    def test_idempotent_duplicate_retry_safe(self) -> None:
        first = self.store.record_event(
            actor=self.writer_actor,
            owner_id=self.owner_id,
            event_type="sync_tick",
            source="synthetic_sync",
            idempotency_key="retry-key-123",
        )
        second = self.store.record_event(
            actor=self.writer_actor,
            owner_id=self.owner_id,
            event_type="sync_tick",
            source="synthetic_sync",
            idempotency_key="retry-key-123",
        )
        self.assertEqual(first["id"], second["id"])
        rows = self.store.query_memory(self.reader_actor, self.owner_id, "event_logs")
        self.assertEqual(len(rows), 1)

    def test_longitudinal_revision_and_epistemic_correction(self) -> None:
        v1 = self.store.upsert_context(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            context_key="sleep_schedule",
            category="lifestyle",
            content={"target_bedtime": "23:30"},
            epistemic_type=EpistemicType.AI_INFERENCE,
            verification_status=VerificationStatus.UNVERIFIED,
            source="ai_inference",
        )
        v2 = self.store.upsert_context(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            context_key="sleep_schedule",
            category="lifestyle",
            content={"target_bedtime": "22:45"},
            epistemic_type=EpistemicType.USER_REPORTED,
            verification_status=VerificationStatus.VERIFIED,
            source="owner_confirmation",
        )
        self.assertEqual(v2["revision"], 2)
        self.assertEqual(v2["supersedes_id"], v1["id"])

        all_ctx = self.store.query_memory(self.owner_actor, self.owner_id, "personal_context")
        statuses = {r["id"]: r["verification_status"] for r in all_ctx}
        self.assertEqual(statuses[v1["id"]], "superseded")
        self.assertEqual(statuses[v2["id"]], "verified")

        # Explicit epistemic correction
        corrected = self.store.correct_record(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            table_name="personal_context",
            record_id=v2["id"],
            new_status=VerificationStatus.OUTDATED,
            reason="Owner shifted schedule for Q1",
            replacement_fields={"content": {"target_bedtime": "22:30"}},
        )
        self.assertEqual(corrected["revision"], 3)
        self.assertEqual(corrected["supersedes_id"], v2["id"])

    def test_workflow_checkpoint_and_cross_ai_resume(self) -> None:
        run = self.store.start_workflow_run(
            actor=self.writer_actor,
            owner_id=self.owner_id,
            workflow_id="weekly_review",
            workflow_version="0.1",
            source="ai-agent-beta",
            timebox_minutes=25,
            pending_steps=["prepare_context", "reflection", "goal_review", "next_week_plan"],
        )
        self.assertEqual(run["status"], "Initiated")

        cp1 = self.store.save_checkpoint(
            actor=self.writer_actor,
            owner_id=self.owner_id,
            run_id=run["id"],
            expected_checkpoint_version=1,
            status=WorkflowRunState.AWAITING_HUMAN_INPUT,
            completed_steps=["prepare_context"],
            pending_steps=["reflection", "goal_review", "next_week_plan"],
            intermediate_results={"open_goals": 2},
            pending_decisions=[{"question": "Confirm priority for next week?"}],
        )
        self.assertEqual(cp1["checkpoint_version"], 2)

        # Stale checkpoint version must fail rather than overwrite
        with self.assertRaises(ConflictError):
            self.store.save_checkpoint(
                actor=self.writer_actor,
                owner_id=self.owner_id,
                run_id=run["id"],
                expected_checkpoint_version=1,
                status=WorkflowRunState.RUNNING,
            )

        # Second AI resumes from checkpoint
        resumed = self.store.resume_workflow_run(self.owner_actor, self.owner_id, run["id"])
        self.assertEqual(resumed["completed_steps"], ["prepare_context"])
        self.assertEqual(resumed["pending_steps"], ["reflection", "goal_review", "next_week_plan"])

        cp2 = self.store.save_checkpoint(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            run_id=run["id"],
            expected_checkpoint_version=resumed["checkpoint_version"],
            status=WorkflowRunState.COMPLETED,
            completed_steps=["prepare_context", "reflection", "goal_review", "next_week_plan"],
            pending_steps=[],
        )
        self.assertEqual(cp2["status"], "Completed")
        self.assertIsNotNone(cp2["ended_at"])

    def test_authorized_export_isolates_owners_and_sensitivity(self) -> None:
        self.store.record_observation(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            domain="work",
            summary="Internal note",
            epistemic_type=EpistemicType.USER_REPORTED,
            sensitivity_level=SensitivityLevel.INTERNAL,
            source="test",
        )
        self.store.record_observation(
            actor=self.owner_actor,
            owner_id=self.owner_id,
            domain="finance",
            summary="Restricted note",
            epistemic_type=EpistemicType.USER_REPORTED,
            sensitivity_level=SensitivityLevel.RESTRICTED,
            source="test",
        )
        other_actor = ActorContext(
            owner_id=self.other_owner_id,
            actor_id="other",
            role=Role.OWNER,
            max_sensitivity=SensitivityLevel.RESTRICTED,
        )
        self.store.record_observation(
            actor=other_actor,
            owner_id=self.other_owner_id,
            domain="work",
            summary="Other owner note",
            epistemic_type=EpistemicType.USER_REPORTED,
            sensitivity_level=SensitivityLevel.INTERNAL,
            source="test",
        )

        # Export with SENSITIVE clearance excludes RESTRICTED and other owner's records
        limited_owner = ActorContext(
            owner_id=self.owner_id,
            actor_id="export-bot",
            role=Role.OWNER,
            max_sensitivity=SensitivityLevel.SENSITIVE,
        )
        exported = self.store.export_owner_memory(limited_owner, self.owner_id)
        obs_list = exported["tables"]["observations"]
        self.assertEqual(len(obs_list), 1)
        self.assertEqual(obs_list[0]["summary"], "Internal note")

    def test_cli_end_to_end_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "smoke.db"
            db_url = f"sqlite:///{db_path.as_posix()}"
            env = {"PYTHONPATH": str(ROOT / "src")}

            subprocess.run(
                [sys.executable, "-m", "personal_erp.memory.cli", "--database-url", db_url, "init-db"],
                check=True,
                capture_output=True,
                env={**__import__("os").environ, **env},
            )
            subprocess.run(
                [sys.executable, "-m", "personal_erp.memory.cli", "--database-url", db_url, "seed-synthetic"],
                check=True,
                capture_output=True,
                env={**__import__("os").environ, **env},
            )
            export_out = subprocess.run(
                [sys.executable, "-m", "personal_erp.memory.cli", "--database-url", db_url, "export"],
                check=True,
                capture_output=True,
                text=True,
                env={**__import__("os").environ, **env},
            )
            payload = json.loads(export_out.stdout)
            self.assertEqual(len(payload["tables"]["workflow_runs"]), 1)
            self.assertEqual(len(payload["tables"]["review_results"]), 1)

    def test_cli_backup_writes_outside_repo_and_blocks_git_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            db_path = tmp_root / "backup_smoke.db"
            db_url = f"sqlite:///{db_path.as_posix()}"
            env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}

            subprocess.run(
                [sys.executable, "-m", "personal_erp.memory.cli", "--database-url", db_url, "init-db"],
                check=True,
                capture_output=True,
                env=env,
            )
            subprocess.run(
                [sys.executable, "-m", "personal_erp.memory.cli", "--database-url", db_url, "seed-synthetic"],
                check=True,
                capture_output=True,
                env=env,
            )

            safe_dir = tmp_root / "outside_backups"
            ok_proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "personal_erp.memory.cli",
                    "--database-url",
                    db_url,
                    "backup",
                    "--owner-id",
                    "synthetic-owner-01",
                    "--out-dir",
                    str(safe_dir),
                ],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            ok_info = json.loads(ok_proc.stdout)
            backup_file = Path(ok_info["path"])
            self.assertTrue(backup_file.exists())
            backed_payload = json.loads(backup_file.read_text(encoding="utf-8"))
            self.assertEqual(len(backed_payload["tables"]["workflow_runs"]), 1)

            # Writing inside a directory containing .git must fail with non-zero exit code
            fake_repo = tmp_root / "fake_repo"
            (fake_repo / ".git").mkdir(parents=True)
            nested = fake_repo / "exports"
            blocked = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "personal_erp.memory.cli",
                    "--database-url",
                    db_url,
                    "backup",
                    "--owner-id",
                    "synthetic-owner-01",
                    "--out-dir",
                    str(nested),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("Refusing to write personal backup", blocked.stderr)


if __name__ == "__main__":
    unittest.main()
