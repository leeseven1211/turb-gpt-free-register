"""单条 Codex 授权受理先持久化，再按原顺序唤醒派发。"""
from unittest.mock import patch

from core.codex import operation_service
from core.operations import task_gateway


def test_single_oauth_submission_notifies_after_persisting_run_and_account():
    email = "fixture@example.test"
    events = []
    created = {"id": 81, "run": {"id": 93, "log_file": None}}

    def create(**_fields):
        events.append("run")
        return created

    with (
        patch.object(operation_service.db, "get_account_by_email", return_value={"id": 7}),
        patch.object(operation_service.db, "account_is_deactivated", return_value=False),
        patch.object(operation_service, "_deployment_unavailable", return_value=None),
        patch.object(operation_service, "_feature_ready", return_value=(True, "")),
        patch.object(operation_service.operation_task_store, "create_runtime_task", side_effect=create),
        patch.object(operation_service.db, "update_account_codex_operation_state",
                     side_effect=lambda *_args, **_kwargs: events.append("account")),
        patch.object(operation_service.task_run_log, "append",
                     side_effect=lambda *_args, **_kwargs: events.append("log")),
        patch.object(operation_service, "_dispatch", side_effect=lambda run_id: events.append(("dispatch", run_id))),
        patch.object(task_gateway, "notify_dispatch", side_effect=lambda: events.append("wake")),
    ):
        result = operation_service.submit(email, config_snapshot={"oauth_driver": "protocol"})

    assert result["accepted"] is True
    assert result["task_id"] == 81 and result["run_id"] == 93
    assert events == ["run", "account", "log", ("dispatch", 93), "wake"]
