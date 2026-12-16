"""刷新入口统一时保持批次冻结证据和新 Run 的明确迁移边界。"""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import Mock, patch

from core.bulk_operations import adapters, catalog, submission
from core.bulk_operations.refresh_compatibility import (
    RETIRED_REASON, batch_parameters, frozen_refresh_retired, same_selection_parameters,
)
from core.storage.operations.bulk_common import BulkError


class RefreshCompatibilityTests(TestCase):
    def setUp(self):
        self.snapshot = {"refresh_driver": "protocol", "refresh_protocol_version": "v2",
                         "auth_profile_mode": "current", "refresh_at_country": "JP",
                         "refresh_at_proxy_mode": "registration", "twofa_driver": "protocol"}

    def test_legacy_request_normalizes_but_public_schema_has_no_version(self):
        for driver in ("v1", "v2", "protocol_v3", "legacy", "protocol"):
            with self.subTest(driver=driver):
                self.assertEqual({"refresh_driver": "protocol"}, catalog.normalize_parameters(
                    "token_refresh", {"refresh_driver": driver, "refresh_protocol_version": "v3"}))
        self.assertEqual({"refresh_driver"}, set(catalog._parameter_schema("token_refresh", {})))
        for value in (False, None, "future"):
            with self.subTest(value=value), self.assertRaises(catalog.ParameterError):
                catalog.normalize_parameters("token_refresh", {"refresh_protocol_version": value})
        with self.assertRaises(catalog.ParameterError):
            catalog.normalize_parameters("token_refresh", {"refresh_driver": "unknown"})

    def test_old_selection_request_keeps_the_original_version_identity(self):
        original = {"refresh_driver": "protocol", "refresh_protocol_version": "v2"}
        changed = {**original, "refresh_protocol_version": "v3"}
        canonical = {"refresh_driver": "protocol"}
        self.assertTrue(same_selection_parameters("token_refresh", original, original, canonical))
        self.assertFalse(same_selection_parameters("token_refresh", changed, original, canonical))
        self.assertTrue(same_selection_parameters("token_refresh", changed, canonical, canonical))
        self.assertTrue(same_selection_parameters("token_refresh", {"refresh_driver": "v2"},
                                                  {"refresh_driver": "v2"}, canonical))
        self.assertFalse(same_selection_parameters("token_refresh", {"refresh_driver": "v3"},
                                                   {"refresh_driver": "v2"}, canonical))
        selection = {"parameters": original}
        self.assertEqual(original, batch_parameters("token_refresh", original, canonical, selection))

    def test_selection_reissue_restores_history_without_capturing_current_config(self):
        parameters = {"refresh_driver": "protocol", "refresh_protocol_version": "v2"}
        source = {"kind": "ids", "entity": "account", "ids": [7]}
        previous = {"id": 9, "action_key": "token_refresh", "action_version": 1,
                    "parameters": parameters, "query_spec": {"source": source}, "config_revision": "4"}
        store = Mock()
        store.find_selection_request.return_value = previous
        payload = {"operation": {"key": "token_refresh"}, "parameters": parameters, "source": source}
        with patch.object(catalog, "capture_settings", side_effect=AssertionError("不应重新捕获配置")):
            result = submission.create_selection(payload, "original", get_store=lambda: store, wake=Mock(), logger=Mock())
        self.assertTrue(result["reused"])
        self.assertEqual(parameters, result["parameters"])
        payload["parameters"] = {**parameters, "refresh_protocol_version": "v3"}
        with self.assertRaises(BulkError) as captured:
            submission.create_selection(payload, "original", get_store=lambda: store, wake=Mock(), logger=Mock())
        self.assertEqual("idempotency_conflict", captured.exception.code)

    def test_unconsumed_old_selection_cannot_create_a_batch(self):
        store = Mock()
        store.get_selection.return_value = {"status": "ready", "parameters": {}, "config_snapshot": self.snapshot}
        payload = {"operation": {"key": "token_refresh"}, "selection_id": 9, "selection_revision": 1}
        with self.assertRaises(BulkError) as captured:
            submission.create_batch(payload, "new-batch", get_store=lambda: store, wake=Mock())
        self.assertEqual(RETIRED_REASON, captured.exception.code)
        store.create_batch.assert_not_called()

    def test_consumed_old_selection_passes_original_parameters_for_hash_recovery(self):
        parameters = {"refresh_driver": "protocol", "refresh_protocol_version": "v2"}
        store = Mock()
        store.get_selection.return_value = {"status": "consumed", "parameters": parameters, "config_snapshot": self.snapshot}
        store.create_batch.return_value = {"reused": True, "id": 3}
        payload = {"operation": {"key": "token_refresh"}, "selection_id": 9,
                   "selection_revision": 1, "parameters": parameters}
        result = submission.create_batch(payload, "old-batch", get_store=lambda: store, wake=Mock())
        self.assertTrue(result["reused"])
        self.assertEqual(parameters, store.create_batch.call_args.kwargs["parameters"])

    def test_frozen_initial_batch_is_rejected_before_any_execution_work(self):
        target = {"target_round_id": 11, "account_id": 7}
        context = {"operation_key": "token_refresh", "config_snapshot": self.snapshot}
        with patch.object(adapters, "execution_work", side_effect=AssertionError("不得准备执行")):
            receipt, = adapters.submit_chunk(object(), [target], context)
        self.assertEqual("not_executed", receipt["disposition"])
        self.assertEqual(RETIRED_REASON, receipt["reason_code"])

    def test_managed_new_round_migrates_only_new_run_and_records_source(self):
        frozen = deepcopy(self.snapshot)
        target = {"target_round_id": 11, "account_id": 7, "source_task_id": 13, "source_run_id_snapshot": 17}
        item = {"target": target, "account": {"id": 7}, "disposition": "ready", "reason_code": None,
                "operation_data": {"force_refresh": True, "refresh_driver": "protocol"}}
        context = {"operation_key": "token_refresh", "config_snapshot": frozen}
        work = Mock()
        work.retry_native.return_value = {11: {"disposition": "created", "task_id": 13, "run_id": 19}}
        with patch.object(adapters, "execution_work", return_value=work), patch.object(
                adapters, "prepare_many", return_value=[item]) as prepare:
            receipt, = adapters.submit_chunk(work, [target], context)
        projected = prepare.call_args.kwargs["context"]["config_snapshot"]
        self.assertNotIn("refresh_protocol_version", projected)
        self.assertEqual("current", projected["auth_profile_mode"])
        self.assertEqual("JP", projected["refresh_at_country"])
        self.assertEqual("registration", projected["refresh_at_proxy_mode"])
        self.assertEqual("protocol", projected["twofa_driver"])
        self.assertEqual(self.snapshot, frozen)
        self.assertEqual("created", receipt["disposition"])
        data = work.retry_native.call_args.args[0][0]["data"]
        self.assertEqual({"source_run_id": 17, "reason": "unified_protocol"}, data["refresh_protocol_migration"])
        self.assertEqual(projected, data["config_snapshot"])

    def test_explicit_retry_without_a_previous_run_can_create_a_new_run(self):
        target = {"target_round_id": 23, "account_id": 7, "retry_from_target_round_id": 11}
        item = {"target": target, "account": {"id": 7}, "disposition": "ready", "reason_code": None}
        context = {"operation_key": "token_refresh", "config_snapshot": self.snapshot}
        created = {23: {"target_round_id": 23, "disposition": "created", "run_id": 29}}
        with patch.object(adapters, "execution_work", return_value=Mock()), patch.object(
                adapters, "prepare_many", return_value=[item]), patch.object(
                adapters, "_submit_fresh", return_value=created) as submit:
            receipt, = adapters.submit_chunk(object(), [target], context)
        self.assertEqual("created", receipt["disposition"])
        new_context = submit.call_args.args[2]
        self.assertNotIn("refresh_protocol_version", new_context["config_snapshot"])
        from core.bulk_operations.refresh_compatibility import migration_receipt
        self.assertEqual({"source_run_id": None, "reason": "unified_protocol", "source_target_round_id": 11},
                         migration_receipt(item, new_context)["refresh_protocol_migration"])

    def test_parent_rust_cannot_hide_old_python_child_until_explicit_new_round(self):
        frozen = {
            "at_refresh_driver": "rust", "refresh_at_enabled": True,
            "child_execution": {"refresh_at": {"refresh_driver": "protocol_v2",
                                                   "refresh_protocol_version": "v2", "refresh_at_country": "JP"}},
        }
        target = {"target_round_id": 23, "account_id": 7}
        context = {"operation_key": "account_completion", "config_snapshot": frozen}
        before = deepcopy(frozen)
        with patch.object(adapters, "execution_work", side_effect=AssertionError("旧父任务不得派生子任务")):
            receipt, = adapters.submit_chunk(object(), [target], context)
        self.assertEqual(RETIRED_REASON, receipt["reason_code"])
        target = {**target, "retry_from_target_round_id": 11}
        item = {"target": target, "account": {"id": 7}, "disposition": "ready", "reason_code": None}
        created = {23: {"target_round_id": 23, "disposition": "created", "run_id": 29}}
        with patch.object(adapters, "execution_work", return_value=Mock()), patch.object(
                adapters, "prepare_many", return_value=[item]), patch.object(
                adapters, "_submit_fresh", return_value=created) as submit:
            receipt, = adapters.submit_chunk(object(), [target], context)
        new_snapshot = submit.call_args.args[2]["config_snapshot"]
        self.assertEqual("created", receipt["disposition"])
        self.assertEqual("rust", new_snapshot["at_refresh_driver"])
        self.assertEqual("protocol", new_snapshot["child_execution"]["refresh_at"]["refresh_driver"])
        self.assertEqual("JP", new_snapshot["child_execution"]["refresh_at"]["refresh_at_country"])
        self.assertEqual(before, frozen)

    def test_unused_refresh_policy_does_not_block_other_operations(self):
        self.assertFalse(frozen_refresh_retired("plan_check", self.snapshot))
        self.assertFalse(frozen_refresh_retired("account_completion", self.snapshot))
        self.assertTrue(frozen_refresh_retired("plan_check", {**self.snapshot, "auto_refresh_at_enabled": True}))
        self.assertFalse(frozen_refresh_retired("token_refresh", {**self.snapshot, "refresh_driver": "rust"}))
