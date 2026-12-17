"""真实 PostgreSQL 验证五层锁链依赖、锁序、候选收敛与准入等价。"""
import unittest
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import managed_claim_fast as batch_facts
from tests.storage_support import managed_admission_lock_chain as support
from tests.storage_support import managed_admission_lock_gate as gates


class ManagedAdmissionLockChainSqlTests(unittest.TestCase):
    def test_scalar_subqueries_are_explicitly_cast_to_arrays_for_all_nine_any_comparisons(self):
        facts = support.compile_facts()
        self.assertFalse(facts["raw_any"])
        self.assertEqual(9, facts["cast_count"])


class ManagedAdmissionLockChainPostgresTests(SettlementClaimReadinessCase):
    def prepare_pair(self):
        _batch, runs = batch_facts.prepare(self.account_ids[:2])
        return runs, support.locate(runs)

    def test_explain_five_lockrows_and_four_aggregate_initplan_dependencies(self):
        _runs, pending = self.prepare_pair()
        facts = support.explain_facts(pending)
        self.assertEqual(5, facts["lock_rows"], facts)
        self.assertEqual({layer: 1 for layer in support.LAYERS}, facts["layers"])
        self.assertEqual(4, len(facts["edges"]))
        for edge in facts["edges"]:
            with self.subTest(edge=edge):
                self.assertTrue(edge["aggregate"], edge)
                self.assertTrue(edge["consumes_previous"], edge)
                self.assertTrue(edge["scalar_initplan"], edge)

    def test_same_prepare_results_and_query_count_seven_to_three(self):
        runs, _pending = self.prepare_pair()
        baseline, candidate = support.compare_prepare(runs)
        for field in ("prepared", "limits", "results"):
            self.assertEqual(baseline[field], candidate[field], field)
        self.assertEqual(7, len(baseline["queries"]), baseline["queries"])
        self.assertEqual(3, len(candidate["queries"]), candidate["queries"])

    def test_busy_control_fallback_and_no_downstream_locks(self):
        runs, pending = self.prepare_pair()
        result = support.control_fallback(runs, pending)
        self.assertEqual({}, result["prepared"])
        self.assertEqual({}, result["limits"])
        self.assertEqual([{"attempted": False, "fallback": True, "blocked_by": []}] * 2, result["results"])
        with support.blocked("controls", pending), support.acquired(pending) as layers:
            self.assertTrue(all(not rows for rows in layers), layers)
            self.assertEqual(["targets", "accounts", "tasks", "runs"],
                             support.probe_downstream_unlocked("controls", pending))

    def test_each_busy_layer_only_removes_candidate_and_never_locks_its_downstream(self):
        _runs, pending = self.prepare_pair()
        for blocked_layer in support.LAYERS[1:]:
            with self.subTest(layer=blocked_layer):
                cutoff = support.LAYERS.index(blocked_layer)
                with support.blocked(blocked_layer, pending), support.acquired(pending) as layers:
                    for position, (field, rows) in enumerate(zip(support.FIELDS, layers)):
                        expected = {item[field] for item in pending.values()}
                        if position >= cutoff:
                            expected.discard(pending[0][field])
                        self.assertEqual(expected, set(rows), (blocked_layer, support.LAYERS[position]))
                    self.assertEqual(list(support.LAYERS[cutoff + 1:]),
                                     support.probe_downstream_unlocked(blocked_layer, pending))

    def test_two_connections_with_reversed_input_keep_same_identity_sets(self):
        runs, pending = self.prepare_pair()
        reverse = support.locate(runs, reverse=True)
        with support.acquired(pending) as forward:
            with support.acquired(reverse) as contended:
                self.assertEqual(set(forward[0]), set(contended[0]))
                self.assertTrue(all(not rows for rows in contended[1:]), contended)
        with support.acquired(reverse) as backward:
            self.assertEqual([set(rows) for rows in forward], [set(rows) for rows in backward])

    def test_runtime_gate_proves_previous_layers_complete_and_current_keys_are_sorted(self):
        _runs, pending = self.prepare_pair()
        for layer in support.LAYERS[1:]:
            with self.subTest(layer=layer):
                gate_identity, observations = gates.runtime_order_observation(pending, layer)
                for (observed_layer, identity), busy in observations.items():
                    position = support.LAYERS.index(observed_layer)
                    cutoff = support.LAYERS.index(layer)
                    expected_busy = position < cutoff or (position == cutoff and identity < gate_identity)
                    self.assertEqual(expected_busy, busy, (layer, observed_layer, identity))

    def test_account_none_keeps_target_task_and_run(self):
        runs, _pending = self.prepare_pair()
        pending, layers = support.account_none(runs)
        self.assertIsNone(pending[0]["account_id"])
        self.assertEqual({pending[1]["account_id"]}, set(layers[2]))
        for position in (0, 1, 3, 4):
            self.assertEqual({row[support.FIELDS[position]] for row in pending.values()}, set(layers[position]))

    def test_independent_fresh_revalidation_sees_committed_round_change(self):
        _runs, pending = self.prepare_pair()
        layers, verified = support.fresh_round_change(pending)
        self.assertEqual({row["id"] for row in pending.values()}, set(layers[4]))
        self.assertEqual(set(layers[4]), set(verified))
        self.assertTrue(all(row["_action"] == "request_stop" for row in verified.values()), verified)


if __name__ == "__main__":
    unittest.main()
