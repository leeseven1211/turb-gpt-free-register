"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import uuid
from unittest.mock import patch
from core.storage.operations import bulk


class BulkApiTestsPart2:
    def test_get_does_not_start_workers_or_execute_external_operations(self):
        with patch("core.bulk_operations.service.start_workers") as start, patch("core.bulk_operations.adapters.submit_chunk") as submit:
            self.get("/catalog")
            self.get("/batches")
        start.assert_not_called()
        submit.assert_not_called()

    def test_selection_replay_survives_configuration_change(self):
        settings = self.get("/catalog")["operations"][0]
        body = {"operation": {"key": "plan_check", "version": 1}, "parameters": {},
                "expected_config_revision": str(settings["effective_settings"]["config_revision"]),
                "source": {"kind": "ids", "ids": [str(self.ids[0])]}}
        key = uuid.uuid4().hex
        first = self.post("/selections", body, key)
        self.assertEqual(first.status_code, 202, first.json)
        with patch("core.bulk_operations.catalog.capture_settings", side_effect=AssertionError("原回执不得读取新配置")):
            again = self.post("/selections", body, key)
        self.assertEqual(again.status_code, 202, again.json)
        self.assertEqual(first.json["data"]["id"], again.json["data"]["id"])

    def test_retired_filter_only_recovers_identical_selection_request(self):
        from core.accounts.query import normalize_query

        key = uuid.uuid4().hex
        query = normalize_query({})
        query["filters"]["risk"] = ["pending"]
        source = {"kind": "query", "query": query}
        saved = bulk.create_selection(request_key=key, source=source, query_spec=query,
                                      operation_key="plan_check", config_revision="old")
        body = {"operation": {"key": "plan_check"}, "source": source, "expected_config_revision": "old"}
        replay = self.post("/selections", body, key)
        self.assertEqual(replay.status_code, 202, replay.json)
        self.assertEqual(replay.json["data"]["id"], str(saved["id"]))
        self.assertEqual(self.post("/selections", body).status_code, 422)
        self.assertEqual(self.post("/selections", {**body, "expected_config_revision": "changed"}, key).status_code, 409)
        query["q"] = "changed"
        self.assertEqual(self.post("/selections", body, key).status_code, 422)

    def test_old_task_retry_header_keeps_one_round(self):
        from core.bulk_operations import adapters
        batch = self.create()
        bulk.process_batch(int(batch["id"]), adapters.submit_chunk)
        task_id = bulk.list_targets(int(batch["id"]))["items"][0]["task_id"]
        headers = {**self.headers, "Idempotency-Key": uuid.uuid4().hex}
        path = f"/api/operations/{task_id}/retry"
        first = self.client.post(path, headers=headers)
        second = self.client.post(path, headers=headers)
        self.assertEqual(first.status_code, 202, first.json)
        self.assertEqual(second.status_code, 202, second.json)
        self.assertEqual(first.json["round_id"], second.json["round_id"])
        rounds = bulk.list_rounds(int(batch["id"]))["items"]
        self.assertEqual(len(rounds), 2)

    def test_history_round_pagination_and_old_round_view(self):
        batch = self.create()
        batch_id = int(batch["id"])
        for _ in range(42):
            rnd = bulk.create_round(batch_id, request_key=uuid.uuid4().hex, source={"view": "current"},
                                    selection={"kind": "result_filter", "states": ["failed"]})
            bulk.freeze_round(rnd["id"])
        detail = self.get(f"/batches/{batch_id}")
        cursor = detail["rounds_next_cursor"]
        seen = {x["id"] for x in detail["rounds_head"]}
        pages = 1
        while cursor:
            data = self.get(f"/batches/{batch_id}/rounds?cursor={cursor}")
            page_ids = {x["id"] for x in data["items"]}
            self.assertFalse(seen & page_ids)
            seen.update(page_ids)
            cursor = data["page"]["next_cursor"]
            pages += 1
        self.assertEqual(len(seen), 43)
        self.assertEqual(pages, 3)
        old = self.get(f'/batches/{batch_id}?view=round&round_id={batch["round_id"]}')
        self.assertEqual(old["selected_round"]["id"], batch["round_id"])

    def test_invalid_revision_is_422(self):
        for revision in (None, True, "1", 0):
            response = self.post("/batches", {"operation": {"key": "plan_check", "version": 1},
                "selection_id": "1", "selection_revision": revision})
            self.assertEqual(response.status_code, 422, response.json)
