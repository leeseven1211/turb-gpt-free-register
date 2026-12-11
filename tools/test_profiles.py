"""Profile selection helpers for the guarded pytest runner."""
from __future__ import annotations

PROFILES = ("default", "extended", "all")

DEFAULT_DATABASE_NODE_IDS = frozenset(
    {
        "tests/storage/test_postgres_store.py::PostgresPrimaryStoreTests::test_read_prefers_postgres_payload_over_compatibility_file",
        "tests/storage/test_postgres_store.py::PostgresPrimaryStoreTests::test_write_commits_postgres_and_refreshes_compatibility_file",
        "tests/storage/test_record_store.py::RecordStoreSchemaTests::test_promoted_and_jsonb_fields_round_trip_as_one_flat_dict",
        "tests/storage/test_record_store.py::AtomicClaimTests::test_only_one_of_many_concurrent_claims_wins",
        "tests/storage/test_record_store.py::CrossTableTransactionTests::test_failure_rolls_back_both_tables",
        "tests/registration/test_registration_storage.py::RegistrationFactsTests::test_job_links_one_attempt_and_retries_add_runs",
        "tests/registration/test_registration_storage.py::RegistrationFactsTests::test_unknown_request_does_not_rewind_and_manual_reconcile_is_terminal",
        "tests/operations/test_operation_task_store.py::OperationTaskStoreTests::test_native_submission_key_is_idempotent",
        "tests/operations/test_operation_task_store.py::OperationTaskStoreTests::test_incremental_event_and_run_log_api_use_explicit_contract",
        "tests/webui/test_webui_auth.py::WebUiAuthTests::test_api_requires_auth_code",
        "tests/webui/test_webui_auth.py::WebUiAuthTests::test_api_accepts_auth_header",
    }
)

EXTENDED_PATHS = frozenset(
    {
        "tests/webui/test_route_contract.py",
        "tests/tools/test_release_checks.py",
        "tests/tools/test_release_runtime_safety.py",
        "tests/tools/test_release_manifest.py",
        "tests/tools/test_release_assets.py",
        "tests/tools/test_release_bootstrap.py",
        "tests/tools/test_release_cli.py",
        "tests/tools/test_release_retired_guard.py",
        "tests/accounts/test_live_check_browser.py",
        # 高耗时/多并发 settlement 压测与真实子进程 HTTP/心跳服务检查（--profile all 时完整运行）
        "tests/accounts/test_settlement_account_adapters.py",
        "tests/accounts/test_settlement_account_route_cleanup.py",
        "tests/accounts/test_settlement_remote_safety.py",
        "tests/codex/test_settlement_codex.py",
        "tests/codex/test_settlement_codex_cleanup.py",
        "tests/operations/test_settlement_cleanup_diagnostics.py",
        "tests/operations/test_settlement_contracts.py",
        "tests/operations/test_settlement_coordinator.py",
        "tests/operations/test_settlement_deadlines.py",
        "tests/operations/test_settlement_gateway.py",
        "tests/operations/test_settlement_leases.py",
        "tests/operations/test_settlement_permits.py",
        "tests/operations/test_settlement_permit_release.py",
        "tests/operations/test_settlement_permit_renewal.py",
        "tests/operations/test_settlement_permit_native_handoff.py",
        "tests/operations/test_settlement_registration_readiness.py",
        "tests/operations/test_settlement_rollback_races.py",
        "tests/runtime/test_settlement_http_readiness.py",
        "tests/runtime/test_settlement_lifecycle.py",
        "tests/storage/test_settlement_deadline.py",
        "tests/auth/test_sentinel_maintenance.py",
        "tests/browser/test_public_asset_cache.py",
        "tests/runtime/test_http_server.py",
        "tests/runtime/test_http_server_limits.py",
        "tests/runtime/test_http_server_process.py",
        "tests/runtime/test_http_server_signals.py",
        "tests/runtime/test_worker_heartbeat.py",
        "tests/runtime/test_worker_owner_loss_entrypoint.py",
    }
)


def marker_expression(profile: str) -> str | None:
    """Return the pytest marker expression for a supported profile."""
    if profile == "default":
        return "not extended"
    if profile == "extended":
        return "extended"
    if profile == "all":
        return None
    raise ValueError(f"未知测试 profile: {profile!r}")


def apply_profile(arguments: list[str], profile: str) -> list[str]:
    """Add the profile selector to pytest arguments without duplicating ``--``."""
    expression = marker_expression(profile)
    values = list(arguments)
    if values and values[0] == "--":
        values.pop(0)
    if any(value in {"-m", "--markexpr"} for value in values):
        raise ValueError("测试 profile 不能与 pytest -m/--markexpr 同时使用")
    if expression is not None:
        values.extend(["-m", expression])
    return values


def classify_node(relative_path: str, nodeid: str, *, is_postgres: bool) -> str | None:
    """Return the marker for a collected node, if it is extended-only."""
    if nodeid in DEFAULT_DATABASE_NODE_IDS:
        return None
    if is_postgres or relative_path in EXTENDED_PATHS:
        return "extended"
    return None
