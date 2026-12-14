"""Codex 关联读取集成测试的 PostgreSQL 样本与返回结构检查。"""

from collections import Counter

from core.storage import admin_repository as repo
from core.storage import records as rs
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import codex_join_support_row_facts1


class CodexJoinFixture(PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        codex_join_support_row_facts1.setUp_init_1()

    def account(self, email, extra_json=None, **fields):
        return record_fixtures.create_account(
            {
                "email": email,
                "extra_json": {} if extra_json is None else extra_json,
                **fields,
            }
        )

    def credential(self, filename, email, **fields):
        return record_fixtures.create_codex_credential(
            {
                "filename": filename,
                "email": email,
                "plan": "free",
                "oauth_status": "missing",
                "created_at": "2026-10-01T00:00:00Z",
                "updated_at": "2026-10-01T00:00:00Z",
                "mtime": "2026-10-01T00:00:00Z",
                **fields,
            }
        )

    def listing(self, *, page=1, size=100, **filters):
        result = repo.list_codex(repo.PageRequest(page, size, filters))
        self.assertIs(type(result["ok"]), bool)
        self.assertIs(type(result["accounts"]), list)
        self.assertIs(type(result["revision"]), str)
        for key in ("total", "page", "page_size", "offset", "limit"):
            self.assertIs(type(result[key]), int, key)
        self.assertEqual(set(result["summary"]), {"total", "exported", "pending"})
        for value in result["summary"].values():
            self.assertIs(type(value), int)
        for values in result["facets"].values():
            self.assertIs(type(values), list)
            for item in values:
                self.assertEqual(set(item), {"value", "count"})
                self.assertIs(type(item["value"]), str)
                self.assertIs(type(item["count"]), int)
        return result

    @staticmethod
    def identities(rows):
        return Counter((row["filename"], row["sub2api_account_id"]) for row in rows)

    @staticmethod
    def facet_counts(result):
        return {name: {item["value"]: item["count"] for item in values} for name, values in result["facets"].items()}
