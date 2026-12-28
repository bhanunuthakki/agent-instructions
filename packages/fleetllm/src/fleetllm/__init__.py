"""Stdlib-only subscription CLI transports, structured JSON repair, policy, and eval math."""

from fleetllm.core import DROP_ENV, Completion, LLMError, Reason, child_env, sha256_text
from fleetllm.policy import (
    AdvisoryJudgeRoute,
    PolicyError,
    RoutingPolicy,
    is_subscription_fallback_disabled,
    load_judge_route,
    load_policy,
    resolve_effort,
    subscription_route,
)
from fleetllm.structured import extract_json, strip_fence, validated

__version__ = "0.1.1"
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
    "is_subscription_fallback_disabled",
    "load_judge_route",
    "load_policy",
    "resolve_effort",
    "sha256_text",
    "strip_fence",
    "subscription_route",
    "validated",
]
