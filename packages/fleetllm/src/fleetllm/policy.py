"""Explicit-path loader for fleet routing policy and advisory judge routes.

Policy JSON files stay in ``agent-instructions/config/`` outside the wheel; callers pass an
explicit path (local checkout or committed CI snapshot) and errors always raise loudly.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

_VALID_EFFORTS: frozenset[str] = frozenset({"low", "medium", "high", "xhigh", "max"})


class PolicyError(RuntimeError):
    """Raised when a policy or judge-route file is missing, unreadable, or malformed."""


@dataclass(frozen=True)
class RoutingPolicy:
    default_application_route: tuple[str, ...]
    allowed_subscription_backends: frozenset[str]
    preferred_provider_order: tuple[str, ...]
    disabled_backends: frozenset[str]
    driver_model: str
    workhorse_model: str
    instructions_home_env: str
    primary_backend_env: str
    fallback_disabled_env: str


@dataclass(frozen=True)
class AdvisoryJudgeRoute:
    backend: str
    model: str
    reasoning_effort: str
    status: str = "advisory_only"
    qualification_receipt: object = None


def _read_json_dict(path: str | Path, label: str) -> dict[str, Any]:
    target = Path(path)
    try:
        raw: object = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PolicyError(f"{label} is unavailable or invalid: {target}") from exc
    if not isinstance(raw, dict):
        raise PolicyError(f"{label} must be a JSON object: {target}")
    return cast(dict[str, Any], raw)


def _str_list(
    source: dict[str, Any], field: str, *, allow_empty: bool = False
) -> tuple[str, ...]:
    raw: object = source.get(field)
    if not isinstance(raw, list):
        raise PolicyError(f"{field} must be a list of non-empty strings")
    items = cast(list[object], raw)
    out: list[str] = []
    for item in items:
        if not isinstance(item, str) or not item.strip():
            raise PolicyError(f"{field} must contain non-empty strings")
        out.append(item.strip())
    if not allow_empty and not out:
        raise PolicyError(f"{field} must not be empty")
    return tuple(out)


def load_policy(path: str | Path) -> RoutingPolicy:
    """Load and validate ``llm_routing_policy.json`` from an explicit path."""
    raw = _read_json_dict(path, "Routing policy")
    if raw.get("$schema") != "internal://llm-routing-policy/v1" or raw.get("schema_version") != 1:
        raise PolicyError("Routing policy has an unsupported schema or version")

    allowed = frozenset(_str_list(raw, "allowed_subscription_backends"))
    route = _str_list(raw, "default_application_route")
    if len(route) != len(set(route)) or not set(route) <= allowed:
        raise PolicyError("default_application_route must be unique and within allowed backends")

    preferred = _str_list(raw, "preferred_provider_order")
    disabled = frozenset(_str_list(raw, "disabled_backends", allow_empty=True))
    if disabled & set(route):
        raise PolicyError("default_application_route must not contain disabled backends")

    raw_roles = raw.get("role_defaults")
    if not isinstance(raw_roles, dict):
        raise PolicyError("role_defaults must be an object")
    roles = cast(dict[str, Any], raw_roles)
    driver, workhorse = roles.get("driver"), roles.get("workhorse")
    if not (
        isinstance(driver, str)
        and driver.strip()
        and isinstance(workhorse, str)
        and workhorse.strip()
    ):
        raise PolicyError("role_defaults.driver and workhorse must be non-empty strings")

    raw_env = raw.get("canonical_environment")
    if not isinstance(raw_env, dict):
        raise PolicyError("canonical_environment must be an object")
    env_map = cast(dict[str, Any], raw_env)
    env_keys = (
        env_map.get("instructions_home"),
        env_map.get("primary_subscription_backend"),
        env_map.get("subscription_fallback_disabled"),
    )
    if not all(isinstance(v, str) and v.strip() for v in env_keys):
        raise PolicyError("canonical_environment entries must be non-empty strings")

    return RoutingPolicy(
        default_application_route=route,
        allowed_subscription_backends=allowed,
        preferred_provider_order=preferred,
        disabled_backends=disabled,
        driver_model=driver.strip(),
        workhorse_model=workhorse.strip(),
        instructions_home_env=str(env_keys[0]).strip(),
        primary_backend_env=str(env_keys[1]).strip(),
        fallback_disabled_env=str(env_keys[2]).strip(),
    )


def _env_flag(environ: Mapping[str, str], name: str) -> bool:
    value = environ.get(name, "").strip().lower()
    if value in {"", "0", "false", "no", "off"}:
        return False
    if value in {"1", "true", "yes", "on"}:
        return True
    raise PolicyError(f"{name} must be a boolean value")


def is_subscription_fallback_disabled(
    environ: Mapping[str, str] | None = None, *, policy: RoutingPolicy
) -> bool:
    """Return whether backend fallback is disabled by env; unrecognized values raise."""
    env = os.environ if environ is None else environ
    return _env_flag(env, policy.fallback_disabled_env)


def subscription_route(
    policy: RoutingPolicy, *, environ: Mapping[str, str] | None = None
) -> tuple[str, ...]:
    """Resolve the application backend order, applying the primary and fallback env overrides."""
    env = os.environ if environ is None else environ
    route = policy.default_application_route
    override = env.get(policy.primary_backend_env)
    primary = route[0] if override is None else override.strip().lower()
    if primary not in route or primary in policy.disabled_backends:
        raise PolicyError(f"{policy.primary_backend_env} must select an enabled route backend")
    if is_subscription_fallback_disabled(env, policy=policy):
        return (primary,)
    return (primary, *(backend for backend in route if backend != primary))


def _receipt_matches_status(status: object, receipt: object) -> bool:
    if status == "advisory_only":
        return receipt is None
    if isinstance(receipt, str):
        return status == "qualified" and bool(receipt.strip())
    return status == "qualified" and isinstance(receipt, dict) and receipt != {}


def load_judge_route(
    path: str | Path,
    *,
    policy: RoutingPolicy | None = None,
) -> AdvisoryJudgeRoute:
    """Load and validate ``judge_route.json`` from an explicit path."""
    raw = _read_json_dict(path, "Advisory judge route")
    backend = raw.get("backend")
    model = raw.get("model")
    effort = raw.get("reasoning_effort")
    if (
        raw.get("$schema") != "internal://advisory-judge-route/v1"
        or raw.get("schema_version") != 1
        or raw.get("transport") != "membership"
        or not _receipt_matches_status(raw.get("status"), raw.get("qualification_receipt"))
        or not isinstance(backend, str)
        or not backend.strip()
        or not isinstance(model, str)
        or not model.strip()
        or not isinstance(effort, str)
        or effort not in _VALID_EFFORTS
    ):
        raise PolicyError("Unsupported or invalid advisory judge route")
    backend = backend.strip()
    if policy is not None and (
        backend not in policy.allowed_subscription_backends or backend in policy.disabled_backends
    ):
        raise PolicyError(f"Advisory judge backend {backend!r} is not allowed by routing policy")
    return AdvisoryJudgeRoute(
        backend=backend,
        model=model.strip(),
        reasoning_effort=effort,
        status=str(raw["status"]),
        qualification_receipt=raw.get("qualification_receipt"),
    )
