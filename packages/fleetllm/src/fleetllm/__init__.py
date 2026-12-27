"""Stdlib-only subscription CLI transports, structured JSON repair, policy, and eval math."""

from fleetllm.core import DROP_ENV, Completion, LLMError, Reason, child_env, sha256_text
from fleetllm.policy import (
    AdvisoryJudgeRoute,
    PolicyError,
    RoutingPolicy,
    load_judge_route,
    load_policy,
)
from fleetllm.structured import extract_json, strip_fence, validated

__version__ = "0.1.0"
__all__ = [
    "AdvisoryJudgeRoute",
    "Completion",
    "DROP_ENV",
    "LLMError",
    "PolicyError",
    "Reason",
    "RoutingPolicy",
    "__version__",
    "child_env",
    "extract_json",
    "load_judge_route",
    "load_policy",
    "sha256_text",
    "strip_fence",
    "validated",
]
