"""验证账号来源使用的分页契约和本地查询路径。"""
from __future__ import annotations

import unittest
from unittest.mock import patch

from core.accounts.search import parse_account_search
from core.sales.source_pages import remote_pages
from core.sales.sources import AccountSource
from core.sales.errors import SalesError
from core.storage import admin_repository


class LocalAccountSourceTests(unittest.TestCase):
    def test_find_accounts_uses_narrow_admin_pages_then_reads_exact_material(self):
        calls = []
        page_rows = [
            {"id": 1001, "email": "Target@Example.test", "archived": True, "plan": "plus"},
            *[
                {"id": index, "email": f"other-{index}@example.test", "archived": False, "plan": "free"}
                for index in range(1000, 501, -1)
            ],
            {"id": 5, "email": "target@example.test", "archived": False, "plan": "plus"},
        ]

        def list_accounts(request, **kwargs):
            calls.append((request, kwargs))
            offset = (request.page - 1) * request.page_size
            return {
                "items": page_rows[offset:offset + request.page_size],
                "total": len(page_rows),
            }

        material = {
            1001: {
                "id": 1001,
                "email": "Target@Example.test",
                "archived": True,
                "plan": "plus",
                "extra_json": {"account_password": "password-9"},
                "totp_secret": "totp-9",
            },
            5: {
                "id": 5,
                "email": "target@example.test",
                "archived": False,
                "plan": "plus",
                "extra_json": {"account_password": "password-5"},
                "totp_secret": "totp-5",
            },
        }

        with patch.object(admin_repository, "list_accounts", side_effect=list_accounts), \
                patch("core.db.list_accounts_page", side_effect=AssertionError("不得扫描兼容全量列表")), \
                patch("core.db.get_account", side_effect=lambda account_id: material.get(account_id)) as get_account:
            result = AccountSource({"id": "local", "kind": "local"}).find_accounts(
                [" TARGET@example.test "],
            )

        self.assertEqual([row["id"] for row in result], [1001, 5])
        self.assertEqual(
            [row["delivery_line"] for row in result],
            [
                "Target@Example.test----password-9----totp-9",
                "target@example.test----password-5----totp-5",
            ],
        )
        self.assertEqual([call[0].page for call in calls], [1, 2])
        self.assertTrue(all(call[0].page_size == 500 for call in calls))
        self.assertTrue(all(call[1] == {
            "archived": "all",
            "q": '邮箱:"target@example.test"',
            "include_facets": False,
        } for call in calls))
        self.assertEqual([call.args[0] for call in get_account.call_args_list], [1001, 5])

    def test_find_accounts_quotes_local_query_values_with_quotes_and_slashes(self):
        email = '"quoted/local"@example.test'

        def list_accounts(request, **kwargs):
            terms = parse_account_search(kwargs["q"])
            self.assertEqual(
                [(term.field, term.value) for term in terms],
                [("email", email)],
            )
            return {
                "items": [{"id": 12, "email": email, "archived": False, "plan": "plus"}],
                "total": 1,
            }

        material = {
            "id": 12,
            "email": email,
            "archived": False,
            "plan": "plus",
            "extra_json": {"account_password": "password-12"},
            "totp_secret": "totp-12",
        }
        with patch.object(admin_repository, "list_accounts", side_effect=list_accounts), \
                patch("core.db.get_account", return_value=material):
            result = AccountSource({"id": "local", "kind": "local"}).find_accounts([email])

        self.assertEqual([row["id"] for row in result], [12])
        self.assertEqual(result[0]["delivery_line"], f"{email}----password-12----totp-12")

    def test_find_accounts_rejects_total_drift_between_pages(self):
        def list_accounts(request, **kwargs):
            return {
                "items": (
                    [
                        {"id": index, "email": "target@example.test"}
                        for index in range(500, 0, -1)
                    ]
                    if request.page == 1
                    else [{"id": 0, "email": "target@example.test"}]
                ),
                "total": 501 if request.page == 1 else 500,
            }

        with patch.object(admin_repository, "list_accounts", side_effect=list_accounts):
            with self.assertRaises(SalesError) as raised:
                AccountSource({"id": "local", "kind": "local"}).find_accounts(
                    ["target@example.test"],
                )
        self.assertEqual("source_response_invalid", raised.exception.code)

    def test_find_accounts_rejects_empty_page_before_total(self):
        with patch.object(
            admin_repository,
            "list_accounts",
            return_value={"items": [], "total": 1},
        ):
            with self.assertRaises(SalesError) as raised:
                AccountSource({"id": "local", "kind": "local"}).find_accounts(
                    ["target@example.test"],
                )
        self.assertEqual("source_response_incomplete", raised.exception.code)


class RemotePageTests(unittest.TestCase):
    def test_pages_use_current_account_query_and_exact_total(self):
        calls = []

        def request(path, query, *, method):
            calls.append((method, path, query))
            return {"items": [{"id": query["page"]}], "total": 2}

        self.assertEqual(remote_pages(request, q="示例"), [{"id": 1}, {"id": 2}])
        self.assertEqual(calls, [
            ("GET", "/api/accounts", {
                "archived": "all", "page": page, "page_size": 500, "include_facets": 0, "q": "示例",
            })
            for page in (1, 2)
        ])

    def test_invalid_totals_never_return_a_partial_page(self):
        for response in ({"items": []}, {"items": [], "total": -1}, {"items": [], "total": None}):
            with self.subTest(response=response), self.assertRaises(SalesError) as raised:
                remote_pages(lambda *args, **kwargs: response, q="")
            self.assertEqual("source_response_invalid", raised.exception.code)
