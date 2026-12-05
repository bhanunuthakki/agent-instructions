#!/usr/bin/env python3
"""Deterministic fleet schedule-registry and frontier-cliff verifier (0 LLM calls).

Asserts exact set equality between:
1. Checked-in Earnings Summary K9 task XMLs (+ `portfolio_tracker_api`) and the
   `fleet_schedule_inventory_v1` block in `.private-state/operations/JOBS.md`.
2. Installed Mac LaunchAgents matching the declared owner prefix and `JOBS.md`.
3. Optional `--live` read-only `python -m kernel.host tasks` output vs. `JOBS.md`.
4. Frontier pricing/deprecation cliff dates via `sync_agent_stubs.detect_frontier_cliff_drift()`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

SNIPPETS_DIR = Path(__file__).resolve().parent
ROOT_REPO = SNIPPETS_DIR.parent
if str(SNIPPETS_DIR) not in sys.path:
    sys.path.insert(0, str(SNIPPETS_DIR))

import private_state  # noqa: E402
import sync_agent_stubs  # noqa: E402

_JSON_BLOCK_RE = re.compile(r"```json\s*(\{.*?\})\s*```", re.DOTALL)
_TASK_ROW_RE = re.compile(r"^([A-Za-z0-9_.-]+)\s+(?:Ready|Running|Disabled|Queued)\b")
_WINDOWS_NON_KERNEL_TASKS = frozenset({"portfolio_tracker_api"})


def load_jobs_inventory(jobs_md: Path) -> dict[str, set[str]]:
    """Parse the first `fleet_schedule_inventory_v1` JSON block from JOBS.md."""
    if not jobs_md.is_file():
        raise FileNotFoundError(f"JOBS.md not found: {jobs_md}")
    text = jobs_md.read_text(encoding="utf-8")
    for match in _JSON_BLOCK_RE.finditer(text):
        try:
            payload = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and "fleet_schedule_inventory_v1" in payload:
            block = payload["fleet_schedule_inventory_v1"]
            if not isinstance(block, dict):
                raise ValueError("fleet_schedule_inventory_v1 must be a JSON object")
            win = block.get("windows_kernel_tasks")
            mac = block.get("mac_launchd_agents")
            if not isinstance(win, list) or not isinstance(mac, list):
                raise ValueError("fleet_schedule_inventory_v1 requires list fields")
            return {
                "windows_kernel_tasks": {str(x) for x in win},
                "mac_launchd_agents": {str(x) for x in mac},
            }
    raise ValueError(f"{jobs_md}: missing fleet_schedule_inventory_v1 JSON block")


def discover_checked_in_kernel_tasks(schedule_dir: Path) -> set[str]:
    """Return task stems from checked-in `*.task.xml` definitions."""
    if not schedule_dir.is_dir():
        raise FileNotFoundError(f"kernel schedule dir not found: {schedule_dir}")
    tasks: set[str] = set()
    for xml_path in sorted(schedule_dir.glob("*.task.xml")):
        stem = xml_path.name[: -len(".task.xml")]
        if stem:
            tasks.add(stem)
    return tasks


def discover_mac_launchd_agents(
    launch_agents_dir: Path, *, prefixes: tuple[str, ...] = ()
) -> set[str]:
    """Return active LaunchAgent labels matching the declared owner prefix(es)."""
    if not launch_agents_dir.is_dir():
        return set()
    labels: set[str] = set()
    for p in sorted(launch_agents_dir.glob("*.plist")):
        if not p.is_file():
            continue
        label = p.name[: -len(".plist")]
        if not prefixes or any(label.startswith(prefix) for prefix in prefixes):
            labels.add(label)
    return labels


def _infer_label_prefixes(labels: set[str]) -> tuple[str, ...]:
    prefixes: set[str] = set()
    for label in labels:
        parts = label.split(".")
        if len(parts) >= 2:
            prefixes.add(f"{parts[0]}.{parts[1]}.")
    return tuple(sorted(prefixes))


def parse_kernel_host_tasks(output: str) -> set[str]:
    """Extract task names from `python -m kernel.host tasks` tabular output."""
    tasks: set[str] = set()
    for line in output.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("task "):
            continue
        m = _TASK_ROW_RE.match(stripped)
        if m:
            tasks.add(m.group(1))
    return tasks


def compare_sets(label: str, expected: set[str], observed: set[str]) -> list[str]:
    """Return deterministic set-difference findings between expected and observed."""
    findings: list[str] = []
    missing = sorted(expected - observed)
    unexpected = sorted(observed - expected)
    if missing:
        findings.append(f"{label}: missing expected item(s): {', '.join(missing)}")
    if unexpected:
        findings.append(f"{label}: unexpected item(s): {', '.join(unexpected)}")
    return findings


def fetch_live_windows_tasks(earnings_repo: Path) -> set[str]:
    """Query live Windows scheduled tasks read-only via `python -m kernel.host tasks`."""
    venv_python = earnings_repo / ".venv" / "bin" / "python"
    python_bin = str(venv_python) if venv_python.is_file() else sys.executable
    env = dict(os.environ)
    src_path = str(earnings_repo / "src")
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}:{existing_pp}" if existing_pp else src_path
    proc = subprocess.run(
        [python_bin, "-m", "kernel.host", "tasks"],
        cwd=str(earnings_repo),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip().splitlines()[-1:] or ["unknown error"]
        raise RuntimeError(f"kernel.host tasks failed (exit {proc.returncode}): {err[0]}")
    tasks = parse_kernel_host_tasks(proc.stdout)
    if not tasks:
        raise RuntimeError("kernel.host tasks returned no parseable task rows")
    return tasks


def run_check(
    *,
    jobs_md: Path,
    kernel_schedule_dir: Path,
    launch_agents_dir: Path | None = None,
    live_windows_tasks: set[str] | None = None,
    frontier_path: Path | None = None,
    today: date | None = None,
) -> list[str]:
    """Run all deterministic fleet schedule and frontier-cliff assertions."""
    findings: list[str] = []
    inventory = load_jobs_inventory(jobs_md)

    checked_in = discover_checked_in_kernel_tasks(kernel_schedule_dir)
    expected_from_source = checked_in | _WINDOWS_NON_KERNEL_TASKS
    findings.extend(
        compare_sets(
            "JOBS.md vs checked-in kernel schedules",
            expected_from_source,
            inventory["windows_kernel_tasks"],
        )
    )

    if launch_agents_dir is not None:
        prefixes = _infer_label_prefixes(inventory["mac_launchd_agents"])
        observed_mac = discover_mac_launchd_agents(launch_agents_dir, prefixes=prefixes)
        findings.extend(
            compare_sets(
                "Mac LaunchAgents vs JOBS.md",
                inventory["mac_launchd_agents"],
                observed_mac,
            )
        )

    if live_windows_tasks is not None:
        findings.extend(
            compare_sets(
                "Live Windows tasks vs JOBS.md",
                inventory["windows_kernel_tasks"],
                live_windows_tasks,
            )
        )

    findings.extend(
        sync_agent_stubs.detect_frontier_cliff_drift(frontier_path, today=today)
    )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify fleet schedules against JOBS.md.")
    parser.add_argument(
        "--jobs-md",
        type=Path,
        default=private_state.private_state_root(ROOT_REPO) / "operations" / "JOBS.md",
    )
    parser.add_argument(
        "--earnings-repo",
        type=Path,
        default=ROOT_REPO.parent / "earnings-summary",
    )
    parser.add_argument(
        "--launch-agents-dir",
        type=Path,
        default=Path.home() / "Library" / "LaunchAgents",
    )
    parser.add_argument(
        "--skip-mac",
        action="store_true",
        help="Skip local Mac LaunchAgents comparison.",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Query live Windows scheduled tasks read-only via `python -m kernel.host tasks`.",
    )
    args = parser.parse_args(argv)

    live_tasks: set[str] | None = None
    if args.live:
        live_tasks = fetch_live_windows_tasks(args.earnings_repo)

    findings = run_check(
        jobs_md=args.jobs_md,
        kernel_schedule_dir=args.earnings_repo / "src" / "kernel" / "schedule",
        launch_agents_dir=None if args.skip_mac else args.launch_agents_dir,
        live_windows_tasks=live_tasks,
    )
    if findings:
        print("[fleet schedule / cliff drift]")
        for item in findings:
            print(f"  ! {item}")
        return 1
    scope = "checked-in + Mac + live Windows + frontier" if args.live else "checked-in + Mac + frontier"
    print(f"[fleet schedule check OK] {scope}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
