"""查活单号受理的占用次序及公开注入点，不访问 PostgreSQL。"""
from types import SimpleNamespace
from unittest.mock import Mock, call, patch, sentinel

import pytest

from core.accounts.liveness import service
from core.storage import db_legacy

ACCOUNT = {"id": 7, "email": "fixture@example.test", "access_token": "fixture-at"}
RECEIPT = {"task_id": 9007199254740993, "run_id": 9007199254740995, "accepted": True}
SNAPSHOT = {"refresh_at_country": "US", "config_snapshot_revision": 23}


@pytest.fixture
def requests():
    events = Mock()
    replacement = {
        "db": events.accounts,
        "account_task_store": events.gateway,
        "logger": events.logger,
        "uuid": SimpleNamespace(uuid4=lambda: SimpleNamespace(hex="synthetic")),
        "register_operation_handlers": events.register,
        "get_config_snapshot": events.snapshot,
        "deployment_unavailable": events.availability,
        "_captured_proxy_source": events.proxy_source,
        "_append_log": events.log,
    }
    events.accounts.get_account.return_value = ACCOUNT
    events.accounts.account_is_deactivated.return_value = False
    events.accounts.claim_account_live_check.return_value = True
    events.gateway.submit_durable_operation.return_value = RECEIPT
    events.availability.return_value = None
    events.proxy_source.return_value = "fixture-pool"
    with patch.multiple(service, **replacement), \
            patch.object(db_legacy, "claim_account_live_check", events.accounts.claim_account_live_check):
        yield events


def enqueue(**options):
    return service.enqueue_account_live_check(
        account_id=7, email=ACCOUNT["email"], trigger="manual",
        config_snapshot=SNAPSHOT, **options,
    )


def action_names(events):
    names = {
        "accounts.claim_account_live_check", "gateway.submit_durable_operation", "register",
        "log", "accounts.update_account_liveness", "cancel",
    }
    return [name for name, _, _ in events.mock_calls if name in names]


def test_unkeyed_claim_precedes_registration_and_durable_submission(requests):
    output = enqueue(idempotency_key="  ", batch_id=" 00017 ")
    assert action_names(requests) == [
        "accounts.claim_account_live_check", "register", "gateway.submit_durable_operation", "log",
    ]
    wire = requests.gateway.submit_durable_operation.call_args.kwargs
    assert wire["source_id"] == "maintenance:live_check:7:synthetic"
    assert wire["idempotency_key"] is None
    assert wire["batch_id"] == 17
    assert wire["dispatch"] is True
    assert wire["config_snapshot"] == SNAPSHOT and wire["config_snapshot"] is not SNAPSHOT
    assert wire["config_allowlist"] == (*service.LIVE_CONFIG_ALLOWLIST, "config_snapshot_revision")
    assert "claim_before_create" not in wire
    assert output["task_id"] == RECEIPT["task_id"] and output["run_id"] == RECEIPT["run_id"]


def test_ordinary_key_conflict_cancels_only_the_new_run_after_submitting(requests):
    requests.accounts.claim_account_live_check.return_value = False
    with patch.object(service, "_cancel_unclaimed_native_run", requests.cancel):
        output = enqueue(idempotency_key=" intent ")

    wire = requests.gateway.submit_durable_operation.call_args.kwargs
    assert wire["source_id"] == "maintenance:live_check:7:intent"
    assert wire["idempotency_key"] == "intent"
    assert "claim_before_create" not in wire
    assert action_names(requests) == [
        "register", "gateway.submit_durable_operation", "accounts.claim_account_live_check", "cancel",
    ]
    requests.cancel.assert_called_once_with(RECEIPT["run_id"], "账号查活业务状态已被其他请求占用")
    assert output["busy"] and not output["accepted"] and output["run_id"] == RECEIPT["run_id"]


def test_ordinary_key_reuse_skips_new_claim_but_keeps_legacy_log(requests):
    requests.gateway.submit_durable_operation.return_value = {**RECEIPT, "reused": True, "busy": True}
    output = enqueue(idempotency_key="active")
    assert action_names(requests) == ["register", "gateway.submit_durable_operation", "log"]
    assert output["accepted"] and output["reused"] and not output["busy"]


@pytest.mark.parametrize("reused", [False, True])
def test_account_request_key_claim_uses_durable_gateway_connection(requests, reused):
    def submit(**wire):
        assert wire["account_request_key"] == "account-request"
        if not reused:
            assert wire["claim_before_create"](sentinel.connection) is True
        return {**RECEIPT, "reused": reused}

    requests.gateway.submit_durable_operation.side_effect = submit
    output = enqueue(account_request_key="account-request", idempotency_key="legacy-key")
    if reused:
        assert action_names(requests) == ["register", "gateway.submit_durable_operation"]
    else:
        assert action_names(requests) == [
            "register", "gateway.submit_durable_operation", "accounts.claim_account_live_check", "log",
        ]
        assert requests.accounts.claim_account_live_check.call_args == call(
            acc_id=7, trigger="manual", conn=sentinel.connection,
        )
    assert output["accepted"] and output["reused"] is reused


@pytest.mark.parametrize("response", [ValueError("fixture error"), {"accepted": False, "error": "fixture error"}])
def test_preclaimed_failure_updates_account_once(requests, response):
    if isinstance(response, Exception):
        requests.gateway.submit_durable_operation.side_effect = response
    else:
        requests.gateway.submit_durable_operation.return_value = response

    output = enqueue()
    assert action_names(requests) == [
        "accounts.claim_account_live_check", "register", "gateway.submit_durable_operation",
        "accounts.update_account_liveness",
    ]
    requests.accounts.update_account_liveness.assert_called_once_with(
        7, {"ok": False, "status": "failed", "error": output["error"]},
    )
    assert not output["accepted"] and not output["busy"]


def test_direct_submit_with_no_snapshot_keeps_current_provider_and_allowlist(requests):
    service._submit_native_live(
        account_id=7, email=ACCOUNT["email"], trigger="manual", task_type="token_refresh",
        force_refresh=True, driver=None, refresh_driver="v3", explicit_proxy_requested=True,
        batch_id=None, idempotency_key=None,
    )
    wire = requests.gateway.submit_durable_operation.call_args.kwargs
    assert wire["config_allowlist"] is service.LIVE_CONFIG_ALLOWLIST
    assert wire["config_snapshot_provider"] is requests.snapshot
    assert "config_snapshot" not in wire
    assert wire["data"]["proxy_source"] == "fixture-pool"
    assert wire["data"]["explicit_proxy_requested"] is True
    requests.proxy_source.assert_called_once_with("token-refresh")
