# -*- coding: utf-8 -*-
import subprocess
import unittest
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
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


class _DashboardMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.filters = {}
        self.config_buttons = []
        self.table = None
        self.button = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "table":
            self.table = attrs.get("data-resizable-table")
        if tag == "th" and "data-column-filter" in attrs:
            self.filters.setdefault(self.table, []).append(attrs["data-column-filter"])
        if tag == "button" and "data-config-domain-v2" in attrs:
            self.button = (attrs["data-config-domain-v2"], [])

    def handle_data(self, data):
        if self.button:
            self.button[1].append(data)

    def handle_endtag(self, tag):
        if tag == "table":
            self.table = None
        if tag == "button" and self.button:
            domain, text = self.button
            self.config_buttons.append((domain, "".join(text).strip()))
            self.button = None


class DashboardUiScriptTests(unittest.TestCase):
    MODERN_COMMON_JS = Path(__file__).resolve().parents[2] / "webui/static/js/shared/common/presentation.js"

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
        source = self.MODERN_COMMON_JS.read_text(encoding="utf-8")
        start = source.index("function taskErrorBadge")
        end = source.index("function jobsV2OpIcons", start)
        function_source = source[start:end]
        harness = f"""
function esc(value) {{ return String(value ?? '').replace(/[&<>]/g, ''); }}
function attrEsc(value) {{ return String(value ?? ''); }}
function short(value, n=40) {{ const text = String(value || ''); return text.length > n ? text.slice(0, n) + '…' : text; }}
{function_source}
const info = {{display_code: 'AUTH-001', error_code: 'external.openai.credential_expired', source: 'external', title: 'OpenAI / ChatGPT · 授权已失效', summary: '授权已失效，请刷新 AT'}};
const badge = taskErrorBadge(info);
if (!badge.includes('AUTH-001')) throw new Error('short code missing');
if (taskErrorDisplayText(info, 'TokenRefreshReauthRequiredError: long raw detail').includes('TokenRefresh')) throw new Error('raw error leaked');
if (!taskErrorDisplayTitle(info, 'TokenRefreshReauthRequiredError: long raw detail').includes('AUTH-001')) throw new Error('title code missing');
console.log('ok');
"""
        result = subprocess.run(
            ["node", "--input-type=commonjs", "-e", harness],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        self.assertEqual(result.stdout.strip(), "ok")

    def test_index_uses_shared_page_asset_content_version(self):
        import ast

        path = Path(__file__).resolve().parents[2] / "webui/routes/dashboard.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        factory = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "create_dashboard_blueprint")
        index = next(node for node in factory.body if isinstance(node, ast.FunctionDef) and node.name == "index")
        index.decorator_list = []
        module = ast.fix_missing_locations(ast.Module(body=[index], type_ignores=[]))
        app = object()
        calls = []
        namespace = {
            "context": SimpleNamespace(app=app),
            "page_asset_version": lambda value: calls.append(value) or "content-version",
            "render_template": lambda template, **values: (template, values),
        }
        exec(compile(module, str(path), "exec"), namespace)
        self.assertEqual(namespace["index"](), ("index.html", {"asset_version": "content-version"}))
        self.assertEqual(calls, [app])


class DashboardStaticAssetTests(unittest.TestCase):
    def test_dashboard_has_one_versioned_lazy_host_and_served_assets(self):
        from html.parser import HTMLParser
        from urllib.parse import parse_qs, urlsplit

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
        hosts = [attrs for _, attrs in parser.nodes if attrs.get("id") == "dashboard-page-root"]
        self.assertEqual(len(hosts), 1)
        versions = []
        for attribute, expected_path in (
            ("data-module-url", "/static/task-center/dashboard.js"),
            ("data-style-url", "/static/task-center/task-center.css"),
        ):
            asset_url = hosts[0][attribute]
            parsed = urlsplit(asset_url)
            self.assertEqual(parsed.path, expected_path)
            version = parse_qs(parsed.query).get("v", [""])[0]
            self.assertTrue(version)
            versions.append(version)
            with client.get(asset_url) as asset:
                self.assertEqual(asset.status_code, 200, asset_url)
                self.assertTrue(asset.data, asset_url)
        scripts = [attrs.get("src", "") for tag, attrs in parser.nodes if tag == "script"]
        scripts_by_path = {}
        for script in scripts:
            scripts_by_path.setdefault(urlsplit(script).path, []).append(script)
        paths = [
            "/static/js/shared/common.js",
            "/static/js/shared/page-bridge.js",
            "/static/js/pages/dashboard/page.js",
            "/static/js/bootstrap.js",
        ]
        indices = []
        for path in paths:
            self.assertEqual(len(scripts_by_path.get(path, [])), 1, path)
            script = scripts_by_path[path][0]
            indices.append(scripts.index(script))
            version = parse_qs(urlsplit(script).query).get("v", [""])[0]
            self.assertTrue(version)
            versions.append(version)
            with client.get(script) as asset:
                self.assertEqual(asset.status_code, 200, script)
        self.assertEqual(indices, sorted(indices))
        self.assertEqual(len(set(versions)), 1)
        self.assertNotIn("/static/task-center/dashboard.js", scripts_by_path)
        for old_host in ("overviewMetrics", "overviewPanels", "overviewCustomizeDrawer"):
            self.assertFalse(any(attrs.get("id") == old_host for _, attrs in parser.nodes), old_host)


class DashboardLegacyLayoutTests(DashboardApiFixture, PostgresTestCase):
    def test_legacy_tables_keep_saved_widths_and_filter_popover_order(self):
        source = self._modern_page_source(self.client.get("/", headers=self.headers))

        self.assertIn("readSavedTableWidths(key, cols.length)", source)
        self.assertIn("columnFilterOptionWidth", source)
        self.assertIn("table.dataset.autoSized", source)
        self.assertLess(
            source.index("renderColumnFilterOptions(document.getElementById(header.dataset.columnFilter))"),
            source.index("positionColumnFilterPopover(header)", source.index("renderColumnFilterOptions(document.getElementById(header.dataset.columnFilter))")),
        )

    def test_navigation_avoids_unnecessary_vertical_scrolling(self):
        response = self.client.get("/", headers=self.headers)
        html = self._modern_page_source(response)
        self.assertIn("padding-left: var(--sidebar-width);", html)
        self.assertIn("main > div { min-width: 0; max-width: 100%; width: 100%; }", html)
        self.assertIn("overscroll-behavior-y: contain;", html)
        config_css = config_style_source()
        self.assertIn(".config-vue-navigation { height: 100%; overflow-y: auto; overscroll-behavior: contain;", config_css)
        self.assertIn("var(--page-gutter) 28px;", html)
        self.assertIn("function containVerticalScroll(el)", html)
        self.assertIn("event.preventDefault();", html)
