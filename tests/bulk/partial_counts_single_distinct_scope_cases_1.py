"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from tests.storage_support import internal_diagnostic_probes as probes
from copy import deepcopy
from unittest.mock import patch
from core.storage.operations import bulk_common as common


class PartialCountsSqlTestsPart1:
    """固定 generic plan 的范围形状，不启动 PostgreSQL。"""

    def query(self, rows, *, by_round=False, partials=()):
        statements = []

        class Cursor:
            def execute(self, query, params):
                statements.append((" ".join(query.split()), params))

            def fetchall(self):
                return list(partials)

        with patch.object(common, "table", lambda name: '"test_partial"."' + name + '"'):
            result = probes.preserve_partial_counts(Cursor(), rows, by_round=by_round)
        self.assertEqual(1, len(statements), "范围修正必须仍是单条集合查询")
        return result, *statements[0]

    def test_single_distinct_scope_uses_scalar_even_with_duplicate_rows(self):
        rows = [{"id": 7, "counts": {"attention_required": 2}},
                {"id": 7, "counts": {"attention_required": 2}},
                {"id": 8, "counts": {"success": 1}}]
        original = deepcopy(rows)
        for by_round in (False, True):
            with self.subTest(by_round=by_round):
                result, query, params = self.query(rows, by_round=by_round, partials=[{"scope_id": 7, "n": 1}])
                column = "tr.round_id" if by_round else "tr.batch_id"
                self.assertIn(column + "=%s::bigint", query)
                self.assertNotIn("ANY(", query)
                self.assertEqual((7,), params)
                self.assertEqual([{"attention_required": 1, "partial_success": 1}] * 2 + [{"success": 1}],
                                 [row["counts"] for row in result])
                self.assertEqual(original, rows)

    def test_many_historical_rounds_keep_array_scope_without_parent_scans(self):
        rows = [{"id": n, "counts": {"attention_required": 1}} for n in (7, 9, 7)]
        result, query, params = self.query(rows, by_round=True, partials=[{"scope_id": 9, "n": 1}])
        self.assertIn("tr.round_id=ANY(%s::bigint[])", query)
        self.assertEqual(1, query.count("%s"))
        self.assertEqual({7, 9}, set(params[0]))
        self.assertIn("partial_candidates AS MATERIALIZED", query)
        self.assertNotIn("operation_selection_targets", query)
        self.assertNotIn("operation_batch_controls", query)
        self.assertEqual([{"attention_required": 1}, {"attention_required": 0, "partial_success": 1},
                          {"attention_required": 1}], [row["counts"] for row in result])

    def test_current_batch_scope_keeps_latest_or_initial_membership(self):
        rows = [{"batch_id": n, "counts": {"attention_required": 1}} for n in (7, 9)]
        result, query, params = self.query(rows)
        self.assertIn("tr.batch_id=ANY(%s::bigint[])", query)
        self.assertEqual({7, 9}, set(params[0]))
        self.assertIn('JOIN "test_partial"."operation_selection_targets" root ON root.id=tr.canonical_target_id', query)
        self.assertIn('JOIN "test_partial"."operation_batch_controls" c ON c.batch_id=tr.batch_id', query)
        self.assertIn("tr.round_id=COALESCE(root.latest_requested_round_id,c.initial_round_id)", query)
        self.assertEqual(rows, result)
