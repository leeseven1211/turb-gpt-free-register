# -*- coding: utf-8 -*-
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

from flask import Flask
from webui.app import create_app
from webui.routes.dashboard import create_dashboard_blueprint
from tests.support_pg import PostgresTestCase
from tests.webui.host_source_support import config_style_source
from tests.webui.dashboard_api_fixture import DashboardApiFixture


class DashboardRouteTests(unittest.TestCase):
    @patch("core.proxy.pool.pool_source", return_value="manual")
    @patch("core.proxy.provider.active_proxy_leases", return_value=[])
    @patch("core.email.supply.email_supply_summary", return_value={
        "sources": [{"source": "outlook", "total": 4, "available": 2}],
    })
    @patch("webui.routes.dashboard.admin_repository.dashboard_aggregates", return_value={
        "accounts": {}, "jobs": {"counts": {}, "today_counts": {}}, "codex": {},
    })
    def test_dashboard_requests_only_the_aggregates_used_by_the_route(self, aggregate, supply, *_mocks):
        app = Flask(__name__)
        context = SimpleNamespace(app=app, logger=app.logger, prepared_downloads={})
        app.register_blueprint(create_dashboard_blueprint(context))

        response = app.test_client().get("/api/dashboard")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["email"]["local_available"], 2)
        aggregate.assert_called_once_with(public_status=True, include_email_status=False)
        supply.assert_called_once_with(include_next_expiry=True)


class DashboardUiScriptTests(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[2]

    def test_compact_account_keeps_registration_driver_without_private_metadata(self):
        from webui.route_helpers import _compact_account_for_list

        compact = _compact_account_for_list({
            "id": 1, "email": "driver@example.test", "registration_driver": "protocol_oss_2",
            "extra_json": '{"account_password":"private-password"}', "access_token": "private-token",
        })
        self.assertEqual(compact["registration_driver"], "protocol_oss_2")
        self.assertNotIn("extra_json", compact)
        self.assertNotIn("access_token", compact)

    def test_task_error_ui_uses_short_code_and_summary_instead_of_raw_message(self):
        import json

        error_labels = (self.ROOT / "frontend/src/shared/errorLabels.ts").read_text(encoding="utf-8")
        catalog = json.loads((self.ROOT / "frontend/src/generated/task-error-labels.json").read_text(encoding="utf-8"))
        diagnostic = json.loads((self.ROOT / "frontend/src/generated/task-diagnostic-labels.json").read_text(encoding="utf-8"))
        self.assertIn("shortErrorLabel", error_labels)
        self.assertIn("catalog.fallback", error_labels)
        self.assertEqual(diagnostic["aliases"].get("AUTH-001"), "external.openai.credential_expired")
        self.assertTrue(diagnostic["reasonLabels"].get("external.openai.credential_expired"))
        self.assertEqual(catalog["displayOverrides"].get("MAIL-BUTLER-AUTH-001"), "邮箱密钥校验失败")

    def test_index_uses_shared_page_asset_content_version(self):
        import ast

        path = self.ROOT / "webui/routes/dashboard.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        factory = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "create_dashboard_blueprint")
        index = next(node for node in factory.body if isinstance(node, ast.FunctionDef) and node.name == "index")
        index.decorator_list = []
        module = ast.fix_missing_locations(ast.Module(body=[index], type_ignores=[]))
        app = object()
        calls = []
        namespace = {
            "context": SimpleNamespace(app=app),
            "console_template_context": lambda value: calls.append(value) or {
                "asset_version": "content-version",
                "console_assets": {"entry_js": "console/assets/main.js", "entry_css": [], "preload_js": []},
            },
            "render_template": lambda template, **values: (template, values),
        }
        exec(compile(module, str(path), "exec"), namespace)
        template_name, template_vars = namespace["index"]()
        self.assertEqual(template_name, "index.html")
        self.assertEqual(template_vars["asset_version"], "content-version")
        self.assertEqual(calls, [app])


class DashboardStaticAssetTests(unittest.TestCase):
    def test_dashboard_has_one_versioned_lazy_host_and_served_assets(self):
        from html.parser import HTMLParser
        from urllib.parse import urlsplit

        class Elements(HTMLParser):
            def __init__(self):
                super().__init__()
                self.nodes = []

            def handle_starttag(self, tag, attrs):
                self.nodes.append((tag, dict(attrs)))

        client = create_app(auth_code="test-auth").test_client()
        response = client.get("/", headers={"X-Auth-Code": "test-auth"})
        self.assertEqual(response.status_code, 200)
        parser = Elements()
        parser.feed(response.get_data(as_text=True))
        hosts = [attrs for _, attrs in parser.nodes if attrs.get("id") == "app"]
        self.assertEqual(len(hosts), 1)
        self.assertEqual(hosts[0].get("data-auth-mode"), "console")

        module_scripts = [
            attrs.get("src", "")
            for tag, attrs in parser.nodes
            if tag == "script" and attrs.get("type") == "module"
        ]
        self.assertEqual(len(module_scripts), 1)
        self.assertTrue(urlsplit(module_scripts[0]).path.startswith("/static/console/assets/"))

        links = [
            attrs.get("href", "")
            for tag, attrs in parser.nodes
            if tag == "link" and attrs.get("rel") in {"stylesheet", "modulepreload"}
        ]
        self.assertTrue(links)
        for asset_url in [*module_scripts, *links]:
            parsed_path = urlsplit(asset_url).path
            self.assertFalse(parsed_path.startswith("/static/js/"), asset_url)
            self.assertFalse(parsed_path.startswith("/static/task-center/"), asset_url)
            self.assertFalse(parsed_path.startswith("/static/css/"), asset_url)
            with client.get(asset_url) as asset:
                self.assertEqual(asset.status_code, 200, asset_url)
                self.assertTrue(asset.data, asset_url)

        for old_host in ("overviewMetrics", "overviewPanels", "overviewCustomizeDrawer"):
            self.assertFalse(any(attrs.get("id") == old_host for _, attrs in parser.nodes), old_host)


class DashboardHostTests(DashboardApiFixture, PostgresTestCase):
    def test_vue_lists_do_not_load_retired_table_scripts_or_global_state(self):
        source = self._modern_page_source(self.client.get("/", headers=self.headers))
        for fragment in ("function _renderPager(", "initColumnFilters(", "initResizableTables(",
                         "const ACCOUNT_SELECTED =", "let JOBS =", "let jobsRequestSequence ="):
            with self.subTest(fragment=fragment):
                self.assertNotIn(fragment, source)

    def test_navigation_avoids_unnecessary_vertical_scrolling(self):
        response = self.client.get("/", headers=self.headers)
        html = self._modern_page_source(response)
        self.assertIn("--sidebar-width", html)
        self.assertIn("overscroll-behavior-y", html)
        shell_css = "\n".join(
            path.read_text(encoding="utf-8")
            for path in sorted((Path(__file__).resolve().parents[2] / "frontend/src/styles/shell").glob("*.css"))
        )
        self.assertIn("padding-left: var(--sidebar-width);", shell_css)
        self.assertIn("overscroll-behavior-y: contain;", shell_css)
        self.assertIn("var(--page-gutter) 28px;", shell_css)
        self.assertIn("main > div", shell_css)
        config_css = config_style_source()
        self.assertIn(".config-vue-navigation { height: 100%; overflow-y: auto; overscroll-behavior: contain;", config_css)
        overlay_ts = (Path(__file__).resolve().parents[2] / "frontend/src/app/navigationOverlay.ts").read_text(encoding="utf-8")
        self.assertIn("function containVerticalScroll", overlay_ts)
        self.assertIn("event.preventDefault();", overlay_ts)
