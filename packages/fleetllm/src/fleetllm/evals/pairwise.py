"""Brand-blind dual-order pairwise runner and Wilson lower bound (mechanism only)."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from fleetllm.core import LLMError
from fleetllm.structured import extract_object

Winner = Literal["incumbent", "candidate", "tie"]
_Verdict = Literal["A", "B", "tie"]
_VERDICTS: dict[str, _Verdict] = {"A": "A", "B": "B", "tie": "tie"}


@dataclass(frozen=True)
class PairwiseOutcome:
    ab: Winner | None
    ba: Winner | None
    judge_errors: int
    agreed: bool


def parse_winner(reply: str) -> Literal["A", "B", "tie"] | None:
    """Extract ``"A"``, ``"B"``, or ``"tie"`` from a pairwise judge JSON reply."""
    winner = extract_object(reply).get("winner")
    return _VERDICTS.get(winner) if isinstance(winner, str) else None


def _invoke_judge(judge: Callable[[str, str], str], first: str, second: str) -> _Verdict | None:
    try:
        return parse_winner(judge(first, second))
    except LLMError:
        return None


def run_dual_order(
    judge: Callable[[str, str], str],
    incumbent_body: str,
    candidate_body: str,
) -> PairwiseOutcome:
    """Run one brand-blind pair in both AB (incumbent first) and BA (candidate first) orders.

    Returns the raw mapped verdicts and error count; callers apply their own promotion policy.
    """
    raw_ab = _invoke_judge(judge, incumbent_body, candidate_body)
    raw_ba = _invoke_judge(judge, candidate_body, incumbent_body)
    errors = int(raw_ab is None) + int(raw_ba is None)
    ab_map: dict[_Verdict, Winner] = {"A": "incumbent", "B": "candidate", "tie": "tie"}
    ba_map: dict[_Verdict, Winner] = {"A": "candidate", "B": "incumbent", "tie": "tie"}
    ab = ab_map[raw_ab] if raw_ab is not None else None
    ba = ba_map[raw_ba] if raw_ba is not None else None
    return PairwiseOutcome(
        ab=ab,
        ba=ba,
        judge_errors=errors,
        agreed=ab is not None and ba is not None and ab == ba,
    )


def wilson_lower_bound(successes: int, n: int, *, z: float = 1.96) -> float:
    """Lower bound of the Wilson score interval for ``successes`` out of ``n``."""
    if n <= 0:
        return 0.0
    p = successes / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    margin = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / denom
    return center - margin
