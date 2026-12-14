"""Team 操作的独立主题回归。"""
from __future__ import annotations
import unittest
from unittest.mock import patch
from core.operations import query_service


from tests.operations.team_operation_client import _client


class TeamOperationHttpTests(unittest.TestCase):
    def test_new_team_column_preserves_old_public_task_shape_and_exact_new_ids(self):
        legacy = query_service.public_operation_record({"id": 41, "status": "success", "team_id": None})
        team = query_service.public_operation_record({
            "id": 42, "status": "success", "team_id": 9007199254740993,
        })
        self.assertEqual({"id": 41, "status": "success"}, legacy)
        self.assertEqual("9007199254740993", team["team_id"])

    def test_team_filter_rejects_invalid_or_repeated_ids_before_storage_read(self):
        client = _client()
        with patch.object(query_service, "list_operations", return_value={"ok": True, "items": [], "total": 0}) as read:
            for value in ("", "0", "-1", "+1", "1.0", "1,2", "12x", "１２", "9223372036854775808"):
                with self.subTest(value=value):
                    response = client.get("/api/operations", query_string={"team_id": value})
                    self.assertEqual(422, response.status_code)
                    self.assertEqual("parameter_invalid", response.get_json()["error_code"])
            self.assertEqual(422, client.get("/api/operations?team_id=12&team_id=13").status_code)
        read.assert_not_called()

    def test_team_filter_keeps_large_id_exact_and_old_query_defaults(self):
        with patch.object(query_service, "list_operations", return_value={"ok": True, "items": [], "total": 0}) as read:
            response = _client().get("/api/operations?team_id=9007199254740993&q=Team&include_batches=0")
        self.assertEqual(200, response.status_code)
        query = read.call_args.args[0]
        self.assertEqual(9007199254740993, query.team_id)
        self.assertEqual(("Team", 1, 50), (query.q, query.page, query.page_size))
        self.assertFalse(query.include_batches)
