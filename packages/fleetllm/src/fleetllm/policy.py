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
_MODEL_EFFORTS: frozenset[str] = _VALID_EFFORTS | {"none"}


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
    model_effort_defaults: tuple[tuple[str, str], ...] = ()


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


def _str_list(source: dict[str, Any], field: str, *, allow_empty: bool = False) -> tuple[str, ...]:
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


def _section(raw: dict[str, Any], field: str) -> dict[str, object]:
    section: object = raw.get(field)
    if not isinstance(section, dict):
        raise PolicyError(f"{field} must be an object")
    return cast(dict[str, object], section)


def _entry(raw: dict[str, Any], field: str, key: str) -> str:
    value = _section(raw, field).get(key)
    if not isinstance(value, str) or not value.strip():
        raise PolicyError(f"{field}.{key} must be a non-empty string")
    return value.strip()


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

    # Optional: committed snapshots older than this field have no effort defaults.
    efforts: dict[str, object] = {}
    if "model_effort_defaults" in raw:
        efforts = _section(raw, "model_effort_defaults")
    for name, effort in efforts.items():
        if not name.strip() or not isinstance(effort, str) or effort not in _MODEL_EFFORTS:
            raise PolicyError("model_effort_defaults must map model names to valid efforts")

    return RoutingPolicy(
        default_application_route=route,
        allowed_subscription_backends=allowed,
        preferred_provider_order=preferred,
        disabled_backends=disabled,
        driver_model=_entry(raw, "role_defaults", "driver"),
        workhorse_model=_entry(raw, "role_defaults", "workhorse"),
        instructions_home_env=_entry(raw, "canonical_environment", "instructions_home"),
        primary_backend_env=_entry(raw, "canonical_environment", "primary_subscription_backend"),
        fallback_disabled_env=_entry(
            raw, "canonical_environment", "subscription_fallback_disabled"
        ),
        model_effort_defaults=tuple((name.strip(), str(e)) for name, e in efforts.items()),
    )


def resolve_effort(
    model: str, *, effort: str | None = None, policy: RoutingPolicy | None = None
) -> str | None:
    """Return the explicit effort, else the policy default, else ``None`` (CLI default)."""
    if effort is not None:
        if effort.strip() not in _MODEL_EFFORTS:
            raise ValueError(f"effort must be one of {sorted(_MODEL_EFFORTS)}")
        return effort.strip()
    return None if policy is None else dict(policy.model_effort_defaults).get(model.strip())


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
