"""宽组只处理普通新候选；兼容回退不重领结果不明的原许可。"""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import concurrency_admission_batch as batch, managed_admission_recovery as recovery
from core.operations import operation_run_admission as admission, settlement
from core.operations.concurrency_policy import ConcurrencyStoreUnavailable
from core.operations.execution_context import AdmissionResult
from core.storage.operations import admission_work
from tests.operations.managed_admission_support import arguments, context, environment, result


def runs(count=64):
    return [{"id": index, "task_id": index, "account_id": index, "batch_id": 12,
             "task_type": "plan_check", "resource_family": "openai_interactive", "status": "queued",
             "started_at": None, "data": {"bulk_target_round_id": index}} for index in range(1, count + 1)]


def argument(run, **_kwargs):
    return {"execution_key": f"operation_run:{run['id']}", "task_type": run["task_type"],
            "run_id": run["id"], "batch_key": f"operation:{run['batch_id']}",
            "extra_scopes": [{"kind": "account", "key": f"{run['account_id']}:{run['resource_family']}",
                              "limit": 1, "units": 1}]}


def converted(group, **_kwargs):
    return [{"admission": AdmissionResult(SimpleNamespace(permit_id=f"permit-{item['run_id']}"))}
            for item in group]


@pytest.fixture
def application(environment, monkeypatch):
    monkeypatch.setattr(admission, "_operation_admission_arguments", argument)
    submit = Mock(side_effect=converted)
    monkeypatch.setattr(batch, "admit_managed_many", submit)
    return submit


@pytest.mark.parametrize("count", [32, 50, 64])
def test_ordinary_candidates_use_one_immediate_group(application, count):
    admitted = admission.admit_operation_runs(runs(count))
    assert [len(call.args[0]) for call in application.call_args_list] == [count]
    assert [item.context.permit_id for item in admitted] == [f"permit-{index}" for index in range(1, count + 1)]


def test_non_ordinary_wide_input_uses_only_eight_item_compatibility_chunks(application):
    candidates = runs()
    candidates[9]["started_at"] = "earlier"
    admitted = admission.admit_operation_runs(candidates)
    assert [len(call.args[0]) for call in application.call_args_list] == [8] * 8
    assert [item.context.permit_id for item in admitted] == [f"permit-{index}" for index in range(1, 65)]


def test_sixty_five_is_rejected_before_argument_or_storage_work(application, monkeypatch):
    prepare = Mock(side_effect=argument)
    monkeypatch.setattr(admission, "_operation_admission_arguments", prepare)
    with pytest.raises(ValueError):
        admission.admit_operation_runs(runs(65))
    prepare.assert_not_called()
    application.assert_not_called()


def test_only_whole_proven_rollback_marker_is_retried_in_eight_item_chunks(application):
    def submit(group, **kwargs):
        if len(group) > 8:
            return [{"admission": AdmissionResult(), "attempted": False, "retry_small": True} for _ in group]
        return converted(group, **kwargs)
    application.side_effect = submit
    admitted = admission.admit_operation_runs(runs())
    assert [len(call.args[0]) for call in application.call_args_list] == [64] + [8] * 8
    assert [item.context.permit_id for item in admitted] == [f"permit-{index}" for index in range(1, 65)]


def test_unknown_wide_result_never_reenters_smaller_transactions(application):
    failure = ConcurrencyStoreUnavailable("合成未知提交")
    failure.admission_results = tuple({"permit_id": f"original-{index}"} for index in range(64))
    failure.commit_uncertain = True
    application.side_effect = failure
    with pytest.raises(ConcurrencyStoreUnavailable) as raised:
        admission.admit_operation_runs(runs())
    assert raised.value is failure
    application.assert_called_once()


def test_storage_pure_retry_marker_is_returned_without_registering_or_reclaiming(environment, monkeypatch):
    storage = Mock(return_value=[{"attempted": False, "blocked_by": [], "retry_small": True} for _ in range(64)])
    monkeypatch.setattr(admission_work, "try_admit_managed_many", storage)
    returned = batch.admit_managed_many(arguments(64), worker_pid=1)
    assert len(returned) == 64
    assert all(item.get("retry_small") and not item["admission"].admitted for item in returned)
    storage.assert_called_once()
    settlement.register_execution.assert_not_called()
    assert not recovery.status_pending()


def test_mixed_retry_marker_and_original_ticket_preserves_one_group_without_retry(environment, monkeypatch):
    def storage(requests, **kwargs):
        kwargs["prepare_policies"](environment.work, tuple(range(len(requests))))
        markers = [{"attempted": False, "blocked_by": [], "retry_small": True} for _ in requests]
        markers[0] = result(requests[0])
        return markers
    stored = Mock(side_effect=storage)
    monkeypatch.setattr(admission_work, "try_admit_managed_many", stored)
    with pytest.raises(ConcurrencyStoreUnavailable):
        batch.admit_managed_many(arguments(64), worker_pid=1)
    pending = next(iter(recovery._PENDING.values()))
    assert len(pending.requests) == len(pending.results) == 64
    assert pending.results[0]["permit_id"] == "permit-1"
    stored.assert_called_once()


@pytest.mark.parametrize("fatal_type", [KeyboardInterrupt, SystemExit])
def test_fatal_second_compatibility_chunk_retains_first_committed_eight(application, environment, fatal_type):
    candidates = runs()
    candidates[0]["started_at"] = "earlier"
    fatal, prefix = fatal_type("合成第二组中断"), []

    def submit(group, **_kwargs):
        if application.call_count > 1:
            raise fatal
        returned = []
        for item in group:
            request = dict(item, execution_id=f"execution-{item['run_id']}")
            committed = context(result(request), request, tuple(item["extra_scopes"]))
            prefix.append(committed)
            returned.append({"admission": AdmissionResult(committed)})
        return returned

    application.side_effect = submit
    with pytest.raises(fatal_type) as raised:
        admission.admit_operation_runs(candidates)
    assert raised.value is fatal
    assert [len(call.args[0]) for call in application.call_args_list] == [8, 8]
    assert tuple(prefix) == fatal.execution_contexts
    pending = next(iter(recovery._PENDING.values()))
    assert pending.committed and len(pending.results) == len(pending.requests) == 8
    assert list(pending.contexts.values()) == prefix
    assert set(pending.contexts) == {f"permit-{index}" for index in range(1, 9)}
    assert environment.gate.reasons() == ("managed_admission_pending",)
