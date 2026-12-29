from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

import llm_policy


def _write_policy(tmp_path: Path, **overrides: object) -> Path:
    """Copy the tracked policy with overrides; a None override removes the field."""
    raw = json.loads(llm_policy.POLICY_PATH.read_text(encoding="utf-8")) | overrides
    path = tmp_path / "policy.json"
    path.write_text(
        json.dumps({key: value for key, value in raw.items() if value is not None}),
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize(
    "roles", [None, {}, {"workhorse": "gemini-4-hydrogen"}, {"driver": ""}, {"driver": 4}]
)
def test_missing_driver_role_fails_loudly(tmp_path: Path, roles: object) -> None:
    with pytest.raises(llm_policy.RoutingPolicyError, match="role_defaults.driver"):
        llm_policy.load_policy(_write_policy(tmp_path, role_defaults=roles))


@pytest.mark.parametrize("disabled", [None, "codex", [""]])
def test_missing_or_invalid_disabled_backends_fails_loudly(
    tmp_path: Path, disabled: object
) -> None:
    with pytest.raises(llm_policy.RoutingPolicyError, match="disabled_backends"):
        llm_policy.load_policy(_write_policy(tmp_path, disabled_backends=disabled))


def test_disabled_backend_in_default_route_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(llm_policy.RoutingPolicyError, match="disabled backend"):
        llm_policy.load_policy(_write_policy(tmp_path, disabled_backends=["claude"]))


def test_resolve_effort_prefers_override_then_policy_default(tmp_path: Path) -> None:
    policy = llm_policy.load_policy()
    assert llm_policy.resolve_effort("gemini-4-neon", policy=policy) == "high"
    assert llm_policy.resolve_effort("gemini-4-neon", effort=" low ", policy=policy) == "low"
    assert llm_policy.resolve_effort("unlisted-model", policy=policy) is None
    assert llm_policy.resolve_effort("gemini-4-neon") == "high"
    assert llm_policy.resolve_effort("unlisted-model") is None
    with pytest.raises(ValueError, match="effort"):
        llm_policy.resolve_effort("gemini-4-neon", effort="extreme", policy=policy)

    # Snapshots committed before the field existed still load.
    older = llm_policy.load_policy(_write_policy(tmp_path, model_effort_defaults=None))
    assert older.model_effort_defaults == ()


@pytest.mark.parametrize(
    "defaults", [["high"], {"": "high"}, {"m": "extreme"}, {"m": None}, {"m": ["high"]}]
)
def test_invalid_model_effort_defaults_fail_loudly(tmp_path: Path, defaults: object) -> None:
    with pytest.raises(llm_policy.RoutingPolicyError, match="model_effort_defaults"):
        llm_policy.load_policy(_write_policy(tmp_path, model_effort_defaults=defaults))


def test_advisory_judge_rejects_disabled_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    policy = replace(llm_policy.load_policy(), disabled_backends=frozenset({"claude"}))
    monkeypatch.setattr(llm_policy, "load_policy", lambda: policy)
    with pytest.raises(llm_policy.RoutingPolicyError, match="disabled by fleet policy"):
        llm_policy.load_advisory_judge_route()


def test_advisory_judge_binding_does_not_claim_blocking_qualification(tmp_path):
    route = llm_policy.load_advisory_judge_route()
    assert route.backend is llm_policy.SubscriptionBackend.CLAUDE
    assert route.model.startswith("claude-")
    path = tmp_path / "judge.json"
    raw = json.loads(llm_policy.JUDGE_ROUTE_PATH.read_text())
    raw["status"] = "qualified"
    path.write_text(json.dumps(raw))
    with pytest.raises(llm_policy.RoutingPolicyError):
        llm_policy.load_advisory_judge_route(path)


def test_application_route_disables_codex_and_prefers_gemini_then_claude() -> None:
    policy = llm_policy.load_policy()
    assert llm_policy.preferred_provider_order(policy) == ("gemini", "claude")
    assert "codex" in policy.disabled_backends
    assert llm_policy.subscription_route(environ={}) == (
        llm_policy.SubscriptionBackend.AGY,
        llm_policy.SubscriptionBackend.CLAUDE,
    )
    assert llm_policy.subscription_route(
        environ={"LLM_PRIMARY_SUBSCRIPTION_BACKEND": "claude"}
    ) == (
        llm_policy.SubscriptionBackend.CLAUDE,
        llm_policy.SubscriptionBackend.AGY,
    )


def test_disabled_codex_override_fails_closed() -> None:
    with pytest.raises(llm_policy.RoutingPolicyError):
        llm_policy.subscription_route(
            environ={"LLM_PRIMARY_SUBSCRIPTION_BACKEND": "codex"}
        )


def test_canonical_fallback_switch_truncates_route() -> None:
    assert llm_policy.is_subscription_fallback_disabled(environ={}) is False
    assert (
        llm_policy.is_subscription_fallback_disabled(
            environ={"LLM_SUBSCRIPTION_FALLBACK_DISABLED": "true"}
        )
        is True
    )
    assert llm_policy.subscription_route(
        environ={"LLM_SUBSCRIPTION_FALLBACK_DISABLED": "true"}
    ) == (llm_policy.SubscriptionBackend.AGY,)


def test_judge_route_must_be_explicit() -> None:
    with pytest.raises(llm_policy.RoutingPolicyError, match="explicit registered"):
        llm_policy.subscription_route(llm_policy.WorkloadClass.JUDGE, environ={})

    assert llm_policy.subscription_route(
        llm_policy.WorkloadClass.JUDGE,
        explicit_judge_route=("claude",),
        environ={
            "LLM_SUBSCRIPTION_FALLBACK_DISABLED": "true",
        },
    ) == (llm_policy.SubscriptionBackend.CLAUDE,)

    with pytest.raises(llm_policy.RoutingPolicyError):
        llm_policy.subscription_route(
            llm_policy.WorkloadClass.JUDGE,
            explicit_judge_route=("claude", "codex"),
            environ={},
        )
