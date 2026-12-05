"""Deterministic offline unit tests for snippets/check_fleet_schedules.py."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

SNIPPETS_DIR = Path(__file__).resolve().parent
if str(SNIPPETS_DIR) not in sys.path:
    sys.path.insert(0, str(SNIPPETS_DIR))

import check_fleet_schedules as cfs  # noqa: E402


def _write_jobs(tmp_path: Path, win_tasks: list[str], mac_agents: list[str]) -> Path:
    jobs_md = tmp_path / "JOBS.md"
    payload = {
        "fleet_schedule_inventory_v1": {
            "verified_at": "2026-12-03T10:00:00Z",
            "windows_kernel_tasks": win_tasks,
            "mac_launchd_agents": mac_agents,
        }
    }
    jobs_md.write_text(
        f"# Jobs\n\n```json\n{json.dumps(payload, indent=2)}\n```\n",
        encoding="utf-8",
    )
    return jobs_md


def _write_schedule_dir(tmp_path: Path, stems: list[str]) -> Path:
    sched = tmp_path / "schedule"
    sched.mkdir()
    for stem in stems:
        (sched / f"{stem}.task.xml").write_text("<Task/>", encoding="utf-8")
    return sched


def _write_frontier(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "model-frontier.REFERENCE.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_parse_kernel_host_tasks_extracts_task_names() -> None:
    sample = (
        "task                   state    last run          result      next run\n"
        "counterread_backup     Ready    2026-12-02 02:40  0           2026-12-03 02:40\n"
        "counterread_eval       Ready    2026-12-01 20:00  0           2027-01-01 20:00\n"
        "counterread_loop       Running  2026-12-03 01:20  267009      2026-12-03 05:20\n"
        "portfolio_tracker_api  Running  2026-12-03 01:48  267009\n"
    )
    assert cfs.parse_kernel_host_tasks(sample) == {
        "counterread_backup",
        "counterread_eval",
        "counterread_loop",
        "portfolio_tracker_api",
    }


def test_run_check_passes_when_sets_match_and_no_cliffs_expired(tmp_path: Path) -> None:
    jobs_md = _write_jobs(
        tmp_path,
        ["counterread_backup", "counterread_eval", "counterread_loop", "portfolio_tracker_api"],
        ["com.example.linear-pipeline-hygiene"],
    )
    sched = _write_schedule_dir(
        tmp_path, ["counterread_backup", "counterread_eval", "counterread_loop"]
    )
    launch = tmp_path / "LaunchAgents"
    launch.mkdir()
    (launch / "com.example.linear-pipeline-hygiene.plist").write_text("<plist/>", encoding="utf-8")
    (launch / "com.example.disabled.plist.disabled").write_text("<plist/>", encoding="utf-8")
    (launch / "com.vendor.updater.plist").write_text("<plist/>", encoding="utf-8")
    frontier = _write_frontier(tmp_path, "**Last refreshed: 2026-12-03. Next review: 2027-01-02.**\n")

    findings = cfs.run_check(
        jobs_md=jobs_md,
        kernel_schedule_dir=sched,
        launch_agents_dir=launch,
        live_windows_tasks={
            "counterread_backup",
            "counterread_eval",
            "counterread_loop",
            "portfolio_tracker_api",
        },
        frontier_path=frontier,
        today=date(2026, 12, 3),
    )
    assert findings == []


def test_run_check_flags_missing_unexpected_tasks_and_expired_cliff(tmp_path: Path) -> None:
    jobs_md = _write_jobs(
        tmp_path,
        ["counterread_backup", "counterread_loop", "portfolio_tracker_api"],
        ["com.example.linear-pipeline-hygiene"],
    )
    sched = _write_schedule_dir(
        tmp_path, ["counterread_backup", "counterread_eval", "counterread_loop"]
    )
    frontier = _write_frontier(
        tmp_path,
        "**Last refreshed: 2026-11-25. Next review: 2026-12-25.**\n"
        "| `model-x` | Google | 2.00 | 10.00 | 3.14 | 1M | intro thru 2026-11-30 | 2026-11-25 | src |\n",
    )

    findings = cfs.run_check(
        jobs_md=jobs_md,
        kernel_schedule_dir=sched,
        launch_agents_dir=None,
        live_windows_tasks={"counterread_backup", "legacy_rogue_task", "portfolio_tracker_api"},
        frontier_path=frontier,
        today=date(2026, 12, 3),
    )
    assert any("counterread_eval" in f for f in findings)
    assert any("legacy_rogue_task" in f for f in findings)
    assert any("counterread_loop" in f for f in findings)
    assert any("model-x" in f and "cliff expired" in f for f in findings)
