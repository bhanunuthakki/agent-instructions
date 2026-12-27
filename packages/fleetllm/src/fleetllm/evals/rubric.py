"""Markdown rubric parser and weighted gate-capped reply scorer."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

_FACET_RE = re.compile(r"^## Facet: (\w+) \[weight: ([0-9.]+)\]", re.MULTILINE)
_GATE_RE = re.compile(r"^## Gate: (\w+) \[cap: ([0-9.]+)\]", re.MULTILINE)
_INCLUDE_RE = re.compile(r"^Include: (\S+)$", re.MULTILINE)
_THRESHOLD_RE = re.compile(r"Pass threshold: ([0-9.]+)")


@dataclass(frozen=True)
class RubricSpec:
    text: str
    threshold: float
    weights: dict[str, float]
    caps: dict[str, float]


@dataclass(frozen=True)
class RubricScore:
    status: Literal["graded", "judge_degraded"]
    score: float | None
    threshold: float
    passed: bool
    scores: dict[str, float]
    missed_checks: tuple[str, ...] | None
    rationale: str | None


def parse_rubric(path: str | Path) -> RubricSpec:
    """Parse a markdown rubric, expanding ``Include: <file>`` directives in the same folder."""
    target = Path(path)
    folder = target.parent
    raw = target.read_text(encoding="utf-8")
    text = _INCLUDE_RE.sub(lambda m: (folder / m.group(1)).read_text(encoding="utf-8"), raw)
    found = _THRESHOLD_RE.search(text)
    threshold = float(found.group(1)) if found else 1.0
    weights = {k: float(w) for k, w in _FACET_RE.findall(text)}
    caps = {k: float(c) for k, c in _GATE_RE.findall(text)}
    return RubricSpec(text=text, threshold=threshold, weights=weights, caps=caps)


def valid_mark(value: object) -> bool:
    """Return True when ``value`` is an exact rubric mark in ``{0.0, 0.5, 1.0}`` (not bool)."""
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and float(value) in {0.0, 0.5, 1.0}
    )


def score_reply(
    reply: str,
    spec: RubricSpec,
    *,
    check_ids: Sequence[str] = (),
) -> RubricScore:
    """Parse a judge JSON reply and compute the weighted, gate-capped rubric score."""
    start, end = reply.find("{"), reply.rfind("}")
    parsed: object = {}
    if 0 <= start < end:
        try:
            parsed = json.loads(reply[start : end + 1])
        except json.JSONDecodeError:
            parsed = {}
    data = cast(dict[str, Any], parsed) if isinstance(parsed, dict) else {}
    raw_marks = data.get("scores")
    raw_checks = data.get("checks")
    marks_in = cast(dict[str, Any], raw_marks) if isinstance(raw_marks, dict) else {}
    checks_in = cast(dict[str, Any], raw_checks) if isinstance(raw_checks, dict) else {}
    rationale_raw = data.get("rationale")
    rationale = rationale_raw if isinstance(rationale_raw, str) else None

    required_keys = [*spec.weights, *spec.caps]
    complete = all(valid_mark(marks_in.get(k)) for k in required_keys) and all(
        isinstance(checks_in.get(cid), bool) for cid in check_ids
    )
    numeric_marks = {k: float(v) for k, v in marks_in.items() if valid_mark(v)}
    if not complete:
        return RubricScore(
            status="judge_degraded",
            score=None,
            threshold=spec.threshold,
            passed=False,
            scores=numeric_marks,
            missed_checks=None,
            rationale=rationale,
        )

    total = sum(float(marks_in[k]) * weight for k, weight in spec.weights.items())
    for gate_key, cap in spec.caps.items():
        if float(marks_in[gate_key]) < 1.0:
            total = min(total, cap)
    rounded = round(total, 4)
    missed = tuple(cid for cid in check_ids if not checks_in[cid])
    return RubricScore(
        status="graded",
        score=rounded,
        threshold=spec.threshold,
        passed=rounded >= spec.threshold,
        scores={k: float(marks_in[k]) for k in required_keys},
        missed_checks=missed,
        rationale=rationale,
    )
