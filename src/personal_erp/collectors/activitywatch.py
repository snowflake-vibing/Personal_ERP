"""Privacy-preserving, read-only local ActivityWatch summary collector (Draft)."""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from personal_erp.memory import (
    ActorContext,
    EpistemicType,
    MemoryStore,
    Role,
    SensitivityLevel,
    VerificationStatus,
)

_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _get_json(url: str, timeout: float = 3.0) -> Any:
    req = urllib.request.Request(url, method="GET")
    with _NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else None


def _parse_event_interval(ev: dict[str, Any]) -> Optional[tuple[float, float]]:
    ts = ev.get("timestamp")
    duration = float(ev.get("duration") or 0.0)
    if not isinstance(ts, str) or not ts.strip() or duration <= 0:
        return None
    try:
        dt = datetime.fromisoformat(ts.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    start = dt.timestamp()
    return (start, start + duration)


def _merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged: list[tuple[float, float]] = [ordered[0]]
    for start, end in ordered[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def _overlap_seconds(
    interval: tuple[float, float],
    merged_targets: list[tuple[float, float]],
    target_ends: list[float],
) -> float:
    w_start, w_end = interval
    if w_end <= w_start or not merged_targets:
        return 0.0
    idx = bisect_right(target_ends, w_start)
    total = 0.0
    while idx < len(merged_targets):
        t_start, t_end = merged_targets[idx]
        if t_start >= w_end:
            break
        overlap = min(w_end, t_end) - max(w_start, t_start)
        if overlap > 0:
            total += overlap
        idx += 1
    return total


def summarize_activitywatch_events(
    window_events: list[dict[str, Any]],
    afk_events: list[dict[str, Any]],
    include_titles: bool = False,
    top_n: int = 10,
) -> dict[str, Any]:
    """Aggregate ActivityWatch window & AFK events using window ∩ not-afk when timestamps exist."""
    active_seconds = 0.0
    afk_seconds = 0.0
    not_afk_intervals: list[tuple[float, float]] = []
    has_afk_timestamps = False

    for ev in afk_events:
        duration = float(ev.get("duration") or 0.0)
        status = (ev.get("data") or {}).get("status")
        interval = _parse_event_interval(ev)
        if interval is not None:
            has_afk_timestamps = True
        if status == "not-afk":
            active_seconds += duration
            if interval is not None:
                not_afk_intervals.append(interval)
        elif status == "afk":
            afk_seconds += duration

    has_window_timestamps = any(_parse_event_interval(ev) is not None for ev in window_events)
    active_filter_applied = bool(afk_events) and has_afk_timestamps and (has_window_timestamps or not window_events)
    merged_not_afk = _merge_intervals(not_afk_intervals) if active_filter_applied else []
    not_afk_ends = [end for _, end in merged_not_afk]

    app_seconds: dict[str, float] = defaultdict(float)
    title_seconds: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    total_window_seconds = 0.0
    active_window_seconds = 0.0

    for ev in window_events:
        duration = float(ev.get("duration") or 0.0)
        if duration <= 0:
            continue
        total_window_seconds += duration
        if active_filter_applied:
            w_interval = _parse_event_interval(ev)
            effective_seconds = _overlap_seconds(w_interval, merged_not_afk, not_afk_ends) if w_interval else 0.0
        else:
            effective_seconds = duration

        if effective_seconds <= 0:
            continue

        active_window_seconds += effective_seconds
        data = ev.get("data") or {}
        app = str(data.get("app") or "unknown").strip() or "unknown"
        app_seconds[app] += effective_seconds
        if include_titles:
            title = str(data.get("title") or "").strip()
            if title:
                sanitized = " ".join(title.split())[:120]
                title_seconds[app][sanitized] += effective_seconds

    sorted_apps = sorted(app_seconds.items(), key=lambda kv: kv[1], reverse=True)[: max(1, top_n)]
    top_apps: list[dict[str, Any]] = []
    for app, sec in sorted_apps:
        entry: dict[str, Any] = {"app": app, "minutes": round(sec / 60.0, 1)}
        if include_titles:
            top_titles = sorted(title_seconds[app].items(), key=lambda kv: kv[1], reverse=True)[:3]
            entry["top_titles"] = [
                {"title": t, "minutes": round(t_sec / 60.0, 1)} for t, t_sec in top_titles
            ]
        top_apps.append(entry)

    return {
        "active_minutes": round(active_seconds / 60.0, 1),
        "afk_minutes": round(afk_seconds / 60.0, 1),
        "active_window_minutes": round(active_window_seconds / 60.0, 1),
        "tracked_window_minutes": round(total_window_seconds / 60.0, 1),
        "active_filter_applied": active_filter_applied,
        "window_event_count": len(window_events),
        "afk_event_count": len(afk_events),
        "titles_included": include_titles,
        "top_apps": top_apps,
    }


def fetch_activitywatch_summary(
    hours: float = 24.0,
    base_url: str = "http://127.0.0.1:5600",
    include_titles: bool = False,
    top_n: int = 10,
    timeout: float = 3.0,
) -> dict[str, Any]:
    """Read local ActivityWatch buckets and return an aggregated summary; degrades gracefully on errors."""
    if hours <= 0:
        raise ValueError("hours must be positive.")

    end_dt = datetime.now(timezone.utc)
    start_dt = end_dt - timedelta(hours=hours)
    root = base_url.rstrip("/")

    try:
        buckets = _get_json(f"{root}/api/0/buckets/", timeout=timeout) or {}
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {"available": False, "reason": f"ActivityWatch unreachable: {exc}"}

    window_bucket = next(
        (bid for bid, meta in buckets.items() if isinstance(meta, dict) and meta.get("type") == "currentwindow"),
        None,
    )
    afk_bucket = next(
        (bid for bid, meta in buckets.items() if isinstance(meta, dict) and meta.get("type") == "afkstatus"),
        None,
    )

    if not window_bucket and not afk_bucket:
        return {"available": False, "reason": "No currentwindow or afkstatus buckets found."}

    query = urllib.parse.urlencode({"start": start_dt.isoformat(), "end": end_dt.isoformat()})
    try:
        window_events = (
            _get_json(f"{root}/api/0/buckets/{urllib.parse.quote(window_bucket)}/events?{query}", timeout=timeout)
            if window_bucket
            else []
        ) or []
        afk_events = (
            _get_json(f"{root}/api/0/buckets/{urllib.parse.quote(afk_bucket)}/events?{query}", timeout=timeout)
            if afk_bucket
            else []
        ) or []
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {"available": False, "reason": f"Failed fetching ActivityWatch events: {exc}"}

    summary = summarize_activitywatch_events(
        window_events=window_events,
        afk_events=afk_events,
        include_titles=include_titles,
        top_n=top_n,
    )
    return {
        "available": True,
        "window_hours": hours,
        "period_start": start_dt.isoformat(),
        "period_end": end_dt.isoformat(),
        **summary,
    }


def persist_activitywatch_summary(
    store: MemoryStore,
    actor: ActorContext,
    owner_id: str,
    summary_dict: dict[str, Any],
    sensitivity_level: SensitivityLevel = SensitivityLevel.INTERNAL,
    idempotency_key: Optional[str] = None,
) -> dict[str, Any]:
    """Explicitly persist an available ActivityWatch summary into state_snapshots."""
    if not summary_dict.get("available"):
        raise ValueError("Cannot persist unavailable ActivityWatch summary.")
    return store.record_snapshot(
        actor=actor,
        owner_id=owner_id,
        snapshot_type="activitywatch_summary",
        state_data=summary_dict,
        epistemic_type=EpistemicType.OBSERVED_DATA,
        verification_status=VerificationStatus.VERIFIED,
        sensitivity_level=sensitivity_level,
        source="activitywatch_local",
        idempotency_key=idempotency_key,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="personal-erp-activitywatch",
        description="Read-only local ActivityWatch summary collector (Draft)",
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:5600")
    parser.add_argument("--hours", type=float, default=12.0)
    parser.add_argument("--top-n", type=int, default=10)
    parser.add_argument("--include-titles", action="store_true", help="Include sanitized window titles")
    parser.add_argument("--persist", action="store_true", help="Opt-in: persist summary into state_snapshots")
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL", "sqlite:///personal_erp_dev.db"),
    )
    parser.add_argument("--owner-id", default="owner-local")
    parser.add_argument("--role", default="writer", choices=[r.value for r in Role])
    parser.add_argument("--max-sensitivity", default="internal", choices=[s.value for s in SensitivityLevel])
    parser.add_argument("--sensitivity", default="internal", choices=[s.value for s in SensitivityLevel])
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    summary = fetch_activitywatch_summary(
        hours=args.hours,
        base_url=args.base_url,
        include_titles=args.include_titles,
        top_n=args.top_n,
    )
    result: dict[str, Any] = {"summary": summary}
    if args.persist and summary.get("available"):
        store = MemoryStore(args.database_url)
        if args.database_url.startswith("sqlite"):
            store.initialize()
        try:
            actor = ActorContext(
                owner_id=args.owner_id,
                actor_id="cli-activitywatch",
                role=Role(args.role),
                max_sensitivity=SensitivityLevel(args.max_sensitivity),
            )
            result["snapshot"] = persist_activitywatch_summary(
                store=store,
                actor=actor,
                owner_id=args.owner_id,
                summary_dict=summary,
                sensitivity_level=SensitivityLevel(args.sensitivity),
            )
        finally:
            store.close()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
