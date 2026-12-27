"""Pure, domain-agnostic evaluation math and parsers (never imports transports)."""

from fleetllm.evals.pairwise import (
    PairwiseOutcome,
    Winner,
    parse_winner,
    run_dual_order,
    wilson_lower_bound,
)
from fleetllm.evals.rubric import RubricScore, RubricSpec, parse_rubric, score_reply, valid_mark
from fleetllm.evals.stats import (
    extreme_flip_count,
    icc_one_way,
    ordinal_krippendorff_alpha,
    pairwise_agreement,
    reason_overlap,
    within_group_sd,
)

__all__ = [
    "PairwiseOutcome",
    "RubricScore",
    "RubricSpec",
    "Winner",
    "extreme_flip_count",
    "icc_one_way",
    "ordinal_krippendorff_alpha",
    "pairwise_agreement",
    "parse_rubric",
    "parse_winner",
    "reason_overlap",
    "run_dual_order",
    "score_reply",
    "valid_mark",
    "wilson_lower_bound",
    "within_group_sd",
]
