"""HME 批量结果与取消阶段的独立展示契约。"""
from unittest.mock import patch
from core.accounts.deactivation import mail_scan as service, settings as mail_settings
from core.operations.progress import build_progress_snapshot
from core.accounts.deactivation import hme_scan
from core.operations.runtime import OperationCancelled
from tests.storage_support import internal_value_observations as values


class HmeReportingCases:
    def test_hme_group_closes_preflight_before_shared_mailbox_and_aggregate_end(self):
        with self._scenario(source="icloud_hide") as scenario:
            self._group(scenario)
            states = self._states(scenario)
            self.assertEqual([("preflight", "running"), ("preflight", "success"), ("mailbox_scan", "running")], states[:3])
            self.assertEqual(("mailbox_scan", "success"), states[-1])
            self.assertLess(scenario.execution.index(("preflight", "success")), scenario.execution.index(("mailbox_call", None)))
            scenario.scans["icloud_hide"].assert_called_once()
            self.assertEqual(2, scenario.finish.call_args.kwargs["result_summary"]["success_count"])


    def test_hme_invalid_targets_only_fail_preflight(self):
        with self._scenario(source="icloud_hide") as scenario:
            self._group(scenario, [{"account_id": 7, "email": "invalid"}])
            self._assert_no_scan(scenario)
            self.assertEqual([("preflight", "running"), ("preflight", "failed")], self._states(scenario))


    def test_hme_running_projection_failure_is_a_preflight_failure(self):
        with self._scenario(source="icloud_hide") as scenario:
            scenario.database.update_account_deactivation_mail.side_effect = [RuntimeError("模拟投影写入失败"), None, None]
            self._group(scenario)
            self._assert_no_scan(scenario)
            self.assertEqual([("preflight", "running"), ("preflight", "failed")], self._states(scenario))


    def test_hme_partial_failure_has_failed_aggregate_after_last_success(self):
        with self._scenario(source="icloud_hide") as scenario:
            scenario.scans["icloud_hide"].side_effect = None
            scenario.scans["icloud_hide"].return_value = {
                "first@example.test": {"ok": False, "error": "模拟单别名失败"},
                "second@example.test": {"ok": True, "detected": False},
            }
            self._group(scenario)
            self.assertEqual(("mailbox_scan", "failed"), self._states(scenario)[-1])
            self.assertEqual("failed", scenario.finish.call_args.kwargs["status"])
            events = [
                {**event, "id": index, "event_type": f"stage.{event['state']}"}
                for index, event in enumerate(scenario.events, 1) if event.get("state")
            ]
            progress = build_progress_snapshot(901, 902, "deactivation_mail", {"status": "failed"}, events)
            self.assertEqual("failed", next(step for step in progress["main_steps"] if step["id"] == "mailbox_scan")["state"])


    def test_hme_result_events_are_bounded_blocks_with_complete_scrubbed_details(self):

        entries = [{"account_id": number, "email": f"alias{number}@example.test"} for number in range(1, 252)]
        with self._scenario(source="icloud_hide") as scenario:
            scenario.scans["icloud_hide"].side_effect = None
            scenario.scans["icloud_hide"].return_value = {
                entry["email"]: {"ok": True, "detected": False} for entry in entries
            }
            scenario.scans["icloud_hide"].return_value[entries[-1]["email"]] = {
                "ok": False, "error": "最后一个别名扫描失败",
            }
            self._group(scenario, entries)
            result_events = [event for event in scenario.events if event.get("event_type", "").startswith("note.")]
            self.assertEqual(3, len(result_events))
            details = [values.scrub_operation_value(event["detail"]) for event in result_events]
            self.assertEqual([100, 100, 51], [len(detail["account_results"]) for detail in details])
            results = [item for detail in details for item in detail["account_results"]]
            self.assertEqual(list(range(1, 252)), [item["account_id"] for item in results])
            self.assertEqual("failed", results[-1]["result_status"])
            self.assertEqual("最后一个别名扫描失败", results[-1]["error"])
            self.assertEqual("最后一个别名扫描失败", details[-1]["error"])
            self.assertEqual(251, details[-1]["completed_count"])
            self.assertEqual(250, details[-1]["success_count"])
            self.assertEqual(1, details[-1]["failed_count"])
            self.assertEqual("ERROR", result_events[-1]["level"])
            self.assertEqual("failed", scenario.finish.call_args.kwargs["status"])


    def test_hme_provider_exception_closes_actual_scan_stage(self):
        with self._scenario(source="icloud_hide") as scenario:
            scenario.scans["icloud_hide"].side_effect = hme_scan.ForwardIMAPError("模拟共享邮箱失败")
            self._group(scenario)
            self.assertEqual(("mailbox_scan", "failed"), self._states(scenario)[-1])
            self.assertIn(("preflight", "success"), self._states(scenario))
            self.assertEqual("failed", scenario.finish.call_args.kwargs["status"])


    def test_hme_cancellation_before_scan_does_not_fabricate_account_stage_failure(self):
        with self._scenario(source="icloud_hide") as scenario:
            scenario.context.checkpoint.side_effect = [None, OperationCancelled("模拟批量预检取消")]
            self._group(scenario)
            self._assert_no_scan(scenario)
            self.assertEqual([("preflight", "running")], self._states(scenario))
            self.assertEqual(2, scenario.finish.call_args.kwargs["result_summary"]["cancelled_count"])
            self.assertFalse(any(event.get("state") == "failed" for event in scenario.events))


    def test_hme_already_cancelled_targets_are_closed_without_provider_call(self):
        with self._scenario(source="icloud_hide") as scenario:
            scenario.context.checkpoint.side_effect = OperationCancelled("模拟批量取消")
            self._group(scenario)
            self._assert_no_scan(scenario)
            cancelled_updates = [
                call.args[0] for call in scenario.database.update_account_deactivation_mail.call_args_list
                if call.args[1].get("status") == "cancelled"
            ]
            self.assertEqual([7, 8], cancelled_updates)
            self.assertEqual("cancelled", scenario.finish.call_args.kwargs["status"])


    def test_hme_cancellation_after_provider_preserves_uncancelled_preflight(self):
        with self._scenario(source="icloud_hide") as scenario:
            def cancel_after_provider(message):
                if message == "批量 HME 检索完成后确认取消状态":
                    raise OperationCancelled("模拟批量扫描取消")
            scenario.context.checkpoint.side_effect = cancel_after_provider
            self._group(scenario)
            self.assertEqual([
                ("preflight", "running"), ("preflight", "success"), ("mailbox_scan", "running"),
            ], self._states(scenario))
            self.assertEqual("cancelled", scenario.finish.call_args.kwargs["status"])


    def test_hme_cancellation_after_first_alias_keeps_main_scan_unfinished(self):
        with self._scenario(source="icloud_hide") as scenario, patch.object(mail_settings, "_HME_PAYLOAD_CHUNK_SIZE", 1):
            result_blocks = 0
            def cancel_before_second_block(message):
                nonlocal result_blocks
                if message == "写回 HME 账号结果前检查取消状态":
                    result_blocks += 1
                    if result_blocks == 2:
                        raise OperationCancelled("模拟第二个分块写回前取消")
            scenario.context.checkpoint.side_effect = cancel_before_second_block
            self._group(scenario)
            self.assertEqual([
                ("preflight", "running"), ("preflight", "success"), ("mailbox_scan", "running"),
            ], self._states(scenario))
            self.assertEqual("cancelled", scenario.finish.call_args.kwargs["status"])
            self.assertEqual(1, scenario.finish.call_args.kwargs["result_summary"]["completed_count"])
            account_events = [event for event in scenario.events if event.get("detail", {}).get("account_results")]
            self.assertEqual([(7, "success"), (8, "cancelled")], [
                (item["account_id"], item["result_status"])
                for event in account_events for item in event["detail"]["account_results"]
            ])
            self.assertTrue(all(event["event_type"].startswith("note.") for event in account_events))
            events = [{
                **event, "id": index,
                "event_type": event.get("event_type") or f"stage.{event['state']}",
            } for index, event in enumerate(scenario.events, 1)]
            progress = build_progress_snapshot(901, 902, "deactivation_mail", {"status": "cancelled"}, events)
            scan = next(step for step in progress["main_steps"] if step["id"] == "mailbox_scan")
            self.assertNotEqual("success", scan["state"])
            self.assertNotEqual("failed", scan["state"])
            self.assertIsNone(scan["completed_at"])


    def test_hme_lost_lease_does_not_finish_or_fabricate_account_failure(self):
        with self._scenario(source="icloud_hide") as scenario:
            def lose_after_provider(message):
                if message == "批量 HME 检索完成后确认取消状态":
                    raise service.account_task_store.OperationLeaseLost("模拟租约丢失")
            scenario.context.checkpoint.side_effect = lose_after_provider
            with self.assertRaises(service.account_task_store.OperationLeaseLost):
                self._group(scenario)
            self.assertEqual([
                ("preflight", "running"), ("preflight", "success"), ("mailbox_scan", "running"),
            ], self._states(scenario))
            scenario.finish.assert_not_called()


