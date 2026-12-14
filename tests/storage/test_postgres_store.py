from tests.storage_support import postgres_contract_probes
# -*- coding: utf-8 -*-
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import db
from core.storage import postgres as postgres_store


class PostgresPrimaryStoreTests(unittest.TestCase):
    def test_read_prefers_postgres_payload_over_compatibility_file(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "accounts.json"
            path.write_text(json.dumps([{"id": 1, "email": "file@example.test"}]), encoding="utf-8")
            expected = [{"id": 2, "email": "postgres@example.test"}]
            with patch.object(postgres_store, "enabled", return_value=True), patch.object(
                postgres_store, "load_collection", return_value=(True, expected)
            ) as load:
                self.assertEqual(postgres_contract_probes.read_legacy_account_collection(path), expected)
            load.assert_called_once_with("accounts.json")

    def test_write_commits_postgres_and_refreshes_compatibility_file(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "jobs.json"
            payload = [{"id": 7, "status": "success"}]
            with patch.object(postgres_store, "enabled", return_value=True), patch.object(
                postgres_store, "save_collection"
            ) as save:
                postgres_contract_probes.write_legacy_job_collection(path, payload)
            save.assert_called_once_with("jobs.json", payload)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), payload)

    def test_pool_defaults_to_max_size_24_when_env_unset(self):
        captured = {}

        class FakePool:
            def __init__(self, target, **kwargs):
                captured["target"] = target
                captured.update(kwargs)

        with (
            patch.dict("os.environ", {}, clear=False),
            patch.object(postgres_store, "_POOLS", {}),
            patch("psycopg_pool.ConnectionPool", FakePool),
        ):
            import os
            os.environ.pop("TURB_DB_POOL_MAX", None)
            postgres_store._pool_for("postgresql://localhost:55432/turb_test", {})

        self.assertEqual(captured["max_size"], 24)


if __name__ == "__main__":
    unittest.main()
