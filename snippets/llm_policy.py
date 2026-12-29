"""Compatibility shim over ``fleetllm.policy`` for existing sibling imports.

``fleetllm.policy`` owns parsing, effort, and route resolution. This module adds the
tracked config paths, enum-typed backends, and the workload-class rule that Judge
routes are never inferred from the ordinary application default.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import replace
from enum import StrEnum
from importlib.util import find_spec
from pathlib import Path

if find_spec("fleetllm") is None:
    sys.path.append(str(Path(__file__).resolve().parents[1] / "packages" / "fleetllm" / "src"))

from fleetllm import policy as _fleet  # noqa: E402
from fleetllm.policy import AdvisoryJudgeRoute, PolicyError, RoutingPolicy  # noqa: E402

POLICY_PATH = Path(__file__).resolve().parents[1] / "config" / "llm_routing_policy.json"
JUDGE_ROUTE_PATH = POLICY_PATH.with_name("judge_route.json")


class RoutingPolicyError(RuntimeError):
    """The fleet routing policy or requested override is invalid."""


class WorkloadClass(StrEnum):
    APPLICATION = "application"
    JUDGE = "judge"


class SubscriptionBackend(StrEnum):
    AGY = "agy"
    CODEX = "codex"
    CLAUDE = "claude"


_WORKLOAD_CLASSES = {
    WorkloadClass.APPLICATION.value: "fleet_default",
    WorkloadClass.JUDGE.value: "explicit_registration_required",
}


@contextmanager
def _routing_errors() -> Iterator[None]:
    try:
        yield
    except PolicyError as exc:
        raise RoutingPolicyError(str(exc)) from exc


def _backends(values: Sequence[str], *, field: str) -> tuple[SubscriptionBackend, ...]:
    try:
        return tuple(SubscriptionBackend(value) for value in values)
    except ValueError as exc:
        raise RoutingPolicyError(f"{field} contains an unsupported backend: {exc}") from None


def load_policy(path: Path = POLICY_PATH) -> RoutingPolicy:
    """Load the fleet policy with enum-typed subscription backends."""
    with _routing_errors():
        # fleetllm does not validate workload classes, and reports an absent
        # role_defaults section without naming the driver.
        raw = _fleet._read_json_dict(path, "Routing policy")
        if raw.get("workload_classes") != _WORKLOAD_CLASSES:
            raise RoutingPolicyError("The workload-class policy is incomplete or unsupported.")
        if not isinstance(raw.get("role_defaults"), dict):
            raise RoutingPolicyError("role_defaults.driver must be a non-empty string.")
        policy = _fleet.load_policy(path)
    return replace(
        policy,
        default_application_route=_backends(
            policy.default_application_route, field="default_application_route"
        ),
        allowed_subscription_backends=frozenset(
            _backends(
                tuple(policy.allowed_subscription_backends), field="allowed_subscription_backends"
            )
        ),
    )


def load_advisory_judge_route(path: Path = JUDGE_ROUTE_PATH) -> AdvisoryJudgeRoute:
    """Load the advisory subscription binding; this cannot qualify a blocking seat."""
    active_policy = load_policy()
    if SubscriptionBackend.CLAUDE in active_policy.disabled_backends:
        raise RoutingPolicyError("Advisory Judge backend is disabled by fleet policy.")
    with _routing_errors():
        route = _fleet.load_judge_route(path, policy=active_policy)
    if (
        route.backend != SubscriptionBackend.CLAUDE
        or route.status != "advisory_only"
        or not route.model.startswith("claude-")
    ):
        raise RoutingPolicyError("Unsupported advisory Judge binding; blocking qualification is separate.")
    return replace(route, backend=SubscriptionBackend.CLAUDE)


def driver_model(policy: RoutingPolicy | None = None) -> str:
    """Return the fleet-configured driver model (for example, 'gemini-4-neon')."""
    return (policy or load_policy()).driver_model


def resolve_effort(
    model: str, *, effort: str | None = None, policy: RoutingPolicy | None = None
) -> str | None:
    """Return the explicit effort, else the policy default, else None (CLI default)."""
    if effort is None and policy is None:
        policy = load_policy()
    return _fleet.resolve_effort(model, effort=effort, policy=policy)


def preferred_provider_order(policy: RoutingPolicy | None = None) -> tuple[str, ...]:
    """Return the fleet-preferred provider order (for example, ('gemini', 'claude'))."""
    return (policy or load_policy()).preferred_provider_order


def is_subscription_fallback_disabled(
    environ: Mapping[str, str] | None = None,
    *,
    policy: RoutingPolicy | None = None,
) -> bool:
    """Return whether provider-family fallback is explicitly disabled by env."""
    with _routing_errors():
        return _fleet.is_subscription_fallback_disabled(environ, policy=policy or load_policy())


def subscription_route(
    workload_class: WorkloadClass = WorkloadClass.APPLICATION,
    *,
    explicit_judge_route: Sequence[str | SubscriptionBackend] | None = None,
    environ: Mapping[str, str] | None = None,
    policy: RoutingPolicy | None = None,
) -> tuple[SubscriptionBackend, ...]:
    """Resolve the governed subscription order for one workload class."""
    active_policy = policy or load_policy()

    if workload_class is WorkloadClass.JUDGE:
        if explicit_judge_route is None:
            raise RoutingPolicyError("Judge routing requires an explicit registered route.")
        route = _backends(explicit_judge_route, field="explicit_judge_route")
        if not route or len(route) != len(set(route)) or not set(route) <= active_policy.allowed_subscription_backends:
            raise RoutingPolicyError("The explicit Judge route must be non-empty, unique, and allowed.")
        return route
    if workload_class is not WorkloadClass.APPLICATION:
        raise RoutingPolicyError(f"Unsupported workload class {workload_class!r}.")
    if explicit_judge_route is not None:
        raise RoutingPolicyError("Ordinary application routing cannot supply a Judge route.")
    with _routing_errors():
        resolved = _fleet.subscription_route(active_policy, environ=environ)
    return _backends(resolved, field="default_application_route")
