"""清理义务组只写一次，同时保留首条幂等、事务和 Team 日志检查点语义。"""
import unittest

from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements
from core.storage.operations.settlement_run_log import TEAM_LOG_CURSOR
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import settlement_cleanup_insert as facts


class CleanupInsertOfflineTests(unittest.TestCase):
    def test_nonempty_group_is_one_insert_in_original_order(self):
        receipt = {"id": 1, "domain_id": "test", "run_id": 2, "run_uuid": "run",
                   "execution_id": "execution", "permit_id": "permit"}
        group = [(kind, str(index), {"position": index}, bool(index)) for index, kind in
                 enumerate(("run_log", "dependency_ready", "resource_release"))]
        result = facts.observe_group(receipt, group)
        self.assertEqual(1, result["inserts"])
        self.assertEqual([item[0] for item in group], result["kinds"])
        self.assertEqual([item[1] for item in group], result["identities"])
        self.assertIsNone(result["result"])

    def test_empty_group_never_inserts_or_reads_receipt(self):
        result = facts.observe_group({}, [])
        self.assertEqual({"inserts": 0, "kinds": [], "identities": [], "result": None}, result)

    def test_large_group_chunks_without_input_limit_or_reordering(self):
        receipt = {"id": 1, "domain_id": "test", "run_id": 2, "run_uuid": "run",
                   "execution_id": "execution", "permit_id": "permit"}
        group = [("resource_release", str(index), {}, True) for index in range(1001)]
        result = facts.observe_group(receipt, group)
        self.assertEqual(2, result["inserts"])
        self.assertEqual([item[0] for item in group], result["kinds"])
        self.assertEqual([item[1] for item in group], result["identities"])


class CleanupInsertPostgresTests(RecoveryPostgresFixture):
    def setUp(self):
        super().setUp()
        self.ticket = {**self._claim_dead(), "lease_requirement": "accountless"}
        self.receipt = settlements.submit_intent(seal_intent(
            kind="terminal", origin=self.ticket, payload={"status": "success"}), domain=self.domain)
        # 先保留真实回执，再为私有插入函数留出本事件的 run_log 唯一键。
        facts.remove_generated_log(self.ticket, self.domain)

    def test_three_kinds_keep_payload_and_blocking_flags(self):
        group = [(kind, "batch-" + kind, {"position": index}, index > 0) for index, kind in
                 enumerate(("run_log", "dependency_ready", "resource_release"))]
        result = facts.write_groups(self.ticket, self.domain, [(group, None)])
        self.assertEqual(1, result["inserts"])
        self.assertEqual([(kind, identity, payload, blocking, {}) for kind, identity, payload, blocking in group],
            [(row["action_kind"], row["resource_identity"], row["payload"], row["blocks_permit"], row["disposition"])
             for row in result["rows"]])

    def test_duplicate_key_keeps_first_payload_blocking_and_team_checkpoint(self):
        event = self.receipt["transition_event_uuid"]
        group = [("run_log", event, {"event_uuid": event, "log_file": "synthetic", "position": index}, bool(index))
                 for index in range(2)]
        checkpoints = [{TEAM_LOG_CURSOR: {"offset": index + 1}} for index in range(2)]
        result = facts.write_groups(self.ticket, self.domain, [(group, "team_outbox_drain")], captures=checkpoints)
        self.assertEqual((1, 2, 1), (result["inserts"], result["captures"], len(result["rows"])))
        row, = result["rows"]
        self.assertEqual(group[0][2], row["payload"])
        self.assertFalse(row["blocks_permit"])
        self.assertEqual(checkpoints[0], row["disposition"])

    def test_explicit_group_wins_over_builtin_and_builtin_still_captures(self):
        event = self.receipt["transition_event_uuid"]
        explicit = [("run_log", event, {"event_uuid": event, "log_file": "synthetic", "source": "explicit"}, True)]
        builtin = [("run_log", event, {"event_uuid": event, "log_file": "synthetic", "source": "builtin"}, False)]
        result = facts.write_groups(self.ticket, self.domain, [(explicit, None), (builtin, "team_outbox_drain")],
                                    captures=[{TEAM_LOG_CURSOR: {"offset": 100}}])
        self.assertEqual((2, 1, 1), (result["inserts"], result["captures"], len(result["rows"])))
        row, = result["rows"]
        self.assertEqual(explicit[0][2], row["payload"])
        self.assertTrue(row["blocks_permit"])
        self.assertEqual({}, row["disposition"])

    def test_second_row_failure_rolls_back_previous_group_and_current_group(self):
        previous = [("run_log", "rollback-previous", {}, False)]
        failing = [("resource_release", "rollback-first", {}, True), (None, "rollback-second", {}, True)]
        result = facts.write_groups(self.ticket, self.domain, [(previous, None), (failing, None)], expect_failure=True)
        self.assertEqual(2, result["inserts"])
        self.assertEqual("23502", result["error"])
        self.assertEqual([], result["rows"])
