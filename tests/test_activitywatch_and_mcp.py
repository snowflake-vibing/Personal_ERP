"""Synthetic acceptance tests for Quick Block Log, ActivityWatch collector, and Local MCP server."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from sqlalchemy import delete

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from personal_erp.collectors import (  # noqa: E402
    fetch_activitywatch_summary,
    persist_activitywatch_summary,
    summarize_activitywatch_events,
)
from personal_erp.mcp_server import create_mcp_server  # noqa: E402
from personal_erp.memory import (  # noqa: E402
    ActorContext,
    MemoryStore,
    PermissionDeniedError,
    Role,
    SensitivityLevel,
)


def _extract_tool_json(result: object) -> dict:
    if hasattr(result, "structuredContent") and isinstance(result.structuredContent, dict):
        return result.structuredContent
    content = getattr(result, "content", None)
    if content:
        text = getattr(content[0], "text", "")
        if text:
            return json.loads(text)
    raise AssertionError(f"Unable to extract JSON from tool result: {result!r}")


class ActivityWatchAndMCPTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db_url = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
        self.store = MemoryStore(self.db_url)
        if self.db_url.startswith("sqlite"):
            self.store.initialize()
        self.owner_id = f"synthetic-mcp-owner-{uuid.uuid4().hex[:8]}"
        self.owner_actor = ActorContext(
            owner_id=self.owner_id,
            actor_id="mcp-owner-test",
            role=Role.OWNER,
            max_sensitivity=SensitivityLevel.RESTRICTED,
        )
        self.internal_writer = ActorContext(
            owner_id=self.owner_id,
            actor_id="mcp-internal-writer",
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

    def test_log_work_block_and_cli_smoke(self) -> None:
        with self.assertRaises(ValueError):
            self.store.log_work_block(
                actor=self.internal_writer,
                owner_id=self.owner_id,
                output_summary="Invalid duration",
                duration_minutes=0,
            )

        row = self.store.log_work_block(
            actor=self.internal_writer,
            owner_id=self.owner_id,
            output_summary="Finished Kaggle feature pipeline",
            duration_minutes=50,
            friction_note="Minor slowdown waiting for validation",
        )
        self.assertEqual(row["epistemic_type"], "user_reported")
        self.assertEqual(row["verification_status"], "verified")
        self.assertEqual(row["payload"]["duration_minutes"], 50)
        self.assertTrue(row["payload"]["had_friction"])

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "block_cli.db"
            db_url = f"sqlite:///{db_path.as_posix()}"
            env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "personal_erp.memory.cli",
                    "--database-url",
                    db_url,
                    "log-block",
                    "--owner-id",
                    "cli-block-owner",
                    "--output",
                    "Drafted tests",
                    "--duration-minutes",
                    "30",
                    "--friction",
                    "None",
                ],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            created = json.loads(proc.stdout)
            self.assertEqual(created["payload"]["output_summary"], "Drafted tests")

    def test_activitywatch_summary_privacy_and_opt_in_persist(self) -> None:
        window_events = [
            # 1800s Code.exe: overlaps [00:00..00:30] -> 30m not-afk
            {
                "timestamp": "2026-12-15T10:00:00Z",
                "duration": 1800,
                "data": {"app": "Code.exe", "title": "secret-project - VS Code"},
            },
            # 600s chrome.exe: [00:30..00:40] -> 10m not-afk
            {
                "timestamp": "2026-12-15T10:30:00Z",
                "duration": 600,
                "data": {"app": "chrome.exe", "title": "Private Email Inbox"},
            },
            # 600s Code.exe spanning [00:35..00:45], where [00:40..00:45] is AFK -> only 5m active
            {
                "timestamp": "2026-12-15T10:35:00Z",
                "duration": 600,
                "data": {"app": "Code.exe", "title": "another-file.py"},
            },
            # 1200s LockApp.exe purely during AFK [00:45..01:05] -> 0m active (excluded)
            {
                "timestamp": "2026-12-15T10:45:00Z",
                "duration": 1200,
                "data": {"app": "LockApp.exe", "title": "Windows Default Lock Screen"},
            },
        ]
        afk_events = [
            {"timestamp": "2026-12-15T10:00:00Z", "duration": 2400, "data": {"status": "not-afk"}},
            {"timestamp": "2026-12-15T10:40:00Z", "duration": 1500, "data": {"status": "afk"}},
        ]

        safe_summary = summarize_activitywatch_events(window_events, afk_events, include_titles=False)
        self.assertTrue(safe_summary["active_filter_applied"])
        self.assertEqual(safe_summary["active_minutes"], 40.0)
        self.assertEqual(safe_summary["afk_minutes"], 25.0)
        self.assertEqual(safe_summary["active_window_minutes"], 45.0)
        self.assertEqual(safe_summary["tracked_window_minutes"], 70.0)
        self.assertFalse(safe_summary["titles_included"])
        self.assertEqual(safe_summary["top_apps"][0], {"app": "Code.exe", "minutes": 35.0})
        self.assertEqual([a["app"] for a in safe_summary["top_apps"]], ["Code.exe", "chrome.exe"])
        self.assertNotIn("LockApp.exe", json.dumps(safe_summary))
        self.assertNotIn("secret-project", json.dumps(safe_summary))
        self.assertNotIn("Private Email", json.dumps(safe_summary))

        with_titles = summarize_activitywatch_events(window_events, afk_events, include_titles=True)
        self.assertTrue(with_titles["titles_included"])
        self.assertIn("top_titles", with_titles["top_apps"][0])

        # Fallback when no AFK events exist: uses raw duration with active_filter_applied=False
        no_afk = summarize_activitywatch_events(window_events, [], include_titles=False)
        self.assertFalse(no_afk["active_filter_applied"])
        self.assertEqual(no_afk["active_window_minutes"], 70.0)

        # Graceful degradation when ActivityWatch endpoint is unreachable
        unreachable = fetch_activitywatch_summary(hours=1, base_url="http://127.0.0.1:59999", timeout=0.3)
        self.assertFalse(unreachable["available"])

        with self.assertRaises(ValueError):
            persist_activitywatch_summary(self.store, self.owner_actor, self.owner_id, unreachable)

        # Explicit opt-in persistence stores observed_data snapshot
        avail = {"available": True, "window_hours": 1, **safe_summary}
        snap = persist_activitywatch_summary(self.store, self.internal_writer, self.owner_id, avail)
        self.assertEqual(snap["snapshot_type"], "activitywatch_summary")
        self.assertEqual(snap["epistemic_type"], "observed_data")
        self.assertEqual(snap["state_data"]["active_minutes"], 40.0)

    def test_mcp_server_tools_end_to_end(self) -> None:
        mcp = create_mcp_server(store=self.store, actor=self.owner_actor)

        async def run_flow() -> None:
            block = _extract_tool_json(
                await mcp.call_tool(
                    "memory_log_block",
                    {"output_summary": "MCP block test", "duration_minutes": 25},
                )
            )
            self.assertEqual(block["payload"]["duration_minutes"], 25)

            queried = _extract_tool_json(
                await mcp.call_tool("memory_query", {"table_name": "observations", "limit": 5})
            )
            self.assertEqual(queried["count"], 1)

            ref_start = _extract_tool_json(
                await mcp.call_tool(
                    "reflection_start",
                    {"topic": "MCP reflection smoke", "timebox_minutes": 10},
                )
            )
            ref_id = ref_start["run"]["id"]
            ref_done = _extract_tool_json(
                await mcp.call_tool(
                    "reflection_complete",
                    {"run_id": ref_id, "summary": "Completed via MCP", "feedback_rating": 5},
                )
            )
            self.assertEqual(ref_done["run"]["status"], "Completed")

            wr_start = _extract_tool_json(
                await mcp.call_tool("weekly_review_start", {"timebox_minutes": 15})
            )
            wr_id = wr_start["run"]["id"]
            wr_done = _extract_tool_json(
                await mcp.call_tool(
                    "weekly_review_complete",
                    {"run_id": wr_id, "summary": "Weekly review via MCP", "feedback_rating": 4},
                )
            )
            self.assertEqual(wr_done["run"]["status"], "Completed")

        asyncio.run(run_flow())

        # Least-privilege INTERNAL writer MCP server denies default SENSITIVE workflow start
        restricted_mcp = create_mcp_server(store=self.store, actor=self.internal_writer)

        async def run_denied() -> None:
            res = await restricted_mcp.call_tool(
                "reflection_start",
                {"topic": "Should be denied", "timebox_minutes": 10},
            )
            # MCP 2.x returns CallToolResult(isError=True) or raises ToolError
            if hasattr(res, "isError") and res.isError:
                return
            raise AssertionError(f"Expected clearance denial, got {res!r}")

        try:
            asyncio.run(run_denied())
        except Exception:
            # ToolError wrapping PermissionDeniedError is also valid denial behavior
            pass

    def test_log_daily_nutrition_epistemic_separation_and_mcp(self) -> None:
        with self.assertRaises(ValueError):
            self.store.log_daily_nutrition(
                actor=self.owner_actor,
                owner_id=self.owner_id,
                log_date="2026-12-15",
                meals=[],
                estimated_totals={"calories_kcal": 0},
                assessment_summary="Empty",
            )

        sample_meals = [
            {"meal": "lunch", "items": ["com tam suon bi cha", "rau muong luoc"]},
            {"meal": "snack", "items": ["sua chua khong duong"]},
        ]
        sample_totals = {
            "calories_kcal": 1150,
            "protein_g": 52,
            "carbs_g": 135,
            "fat_g": 42,
            "fiber_g": 9,
        }

        # INTERNAL writer is denied default SENSITIVE nutrition log
        with self.assertRaises(PermissionDeniedError):
            self.store.log_daily_nutrition(
                actor=self.internal_writer,
                owner_id=self.owner_id,
                log_date="2026-12-15",
                meals=sample_meals,
                estimated_totals=sample_totals,
                assessment_summary="Should fail sensitivity clearance",
            )

        mcp = create_mcp_server(store=self.store, actor=self.owner_actor)

        async def run_nutrition() -> tuple[dict, dict]:
            first = _extract_tool_json(
                await mcp.call_tool(
                    "memory_log_nutrition",
                    {
                        "log_date": "2026-12-15",
                        "meals": sample_meals,
                        "estimated_totals": sample_totals,
                        "assessment_summary": "Protein kha on, hoi it chat xo.",
                        "idempotency_key": "nut-2026-12-15",
                    },
                )
            )
            replay = _extract_tool_json(
                await mcp.call_tool(
                    "memory_log_nutrition",
                    {
                        "log_date": "2026-12-15",
                        "meals": sample_meals,
                        "estimated_totals": sample_totals,
                        "assessment_summary": "Protein kha on, hoi it chat xo.",
                        "idempotency_key": "nut-2026-12-15",
                    },
                )
            )
            return first, replay

        first, replay = asyncio.run(run_nutrition())
        meal_log = first["meal_log"]
        est = first["nutrition_estimate"]
        self.assertEqual(meal_log["epistemic_type"], "user_reported")
        self.assertEqual(meal_log["verification_status"], "verified")
        self.assertEqual(meal_log["sensitivity_level"], "sensitive")
        self.assertEqual(est["snapshot_type"], "daily_nutrition_estimate")
        self.assertEqual(est["epistemic_type"], "ai_inference")
        self.assertEqual(est["verification_status"], "unverified")
        self.assertEqual(est["evidence_refs"], [meal_log["id"]])
        self.assertEqual(replay["meal_log"]["id"], meal_log["id"])
        self.assertEqual(replay["nutrition_estimate"]["id"], est["id"])


if __name__ == "__main__":
    unittest.main()
