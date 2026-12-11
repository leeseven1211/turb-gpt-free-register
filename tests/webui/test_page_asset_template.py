import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from webui.assets import page_asset_version


class PageAssetTemplateTests(unittest.TestCase):
    def test_rendered_index_versions_all_linked_static_assets_together(self):
        from webui.app import create_app

        class Elements(HTMLParser):
            def __init__(self):
                super().__init__()
                self.urls = []
                self.scripts = []

            def handle_starttag(self, tag, attributes):
                script = dict(attributes)
                if tag == "script" and script.get("src"):
                    self.scripts.append((urlsplit(script["src"]).path, script))
                for name, value in attributes:
                    if name in {"src", "href", "data-module-url", "data-style-url"} and value:
                        if urlsplit(value).path.startswith("/static/"):
                            self.urls.append(value)

        app = create_app(auth_code="asset-test")
        parser = Elements()
        response = app.test_client().get("/", headers={"X-Auth-Code": "asset-test"})
        self.assertEqual(response.status_code, 200)
        parser.feed(response.get_data(as_text=True))
        paths = {urlsplit(url).path for url in parser.urls}
        for page in ("accounts", "codex", "config", "dashboard", "email",
                     "proxy", "registration", "sales", "bulk", "task-center"):
            self.assertIn(f"/static/task-center/{page}.js", paths)
        for path in sorted(paths):
            if path.startswith("/static/task-center/"):
                self.assertTrue(
                    (Path(app.static_folder) / path.removeprefix("/static/")).is_file(),
                    path,
                )
        self.assertIn("/static/task-center/task-center.css", paths)
        self.assertIn("/static/js/pages/proxy/traffic.js", paths)
        self.assertIn("/static/js/shared/common.js", paths)
        metadata_path = "/static/js/shared/account-filter-metadata.js"
        ordered_paths = [urlsplit(url).path for url in parser.urls]
        self.assertLess(ordered_paths.index(metadata_path), ordered_paths.index("/static/js/shared/common.js"))
        self.assertTrue((Path(app.static_folder) / metadata_path.removeprefix("/static/")).is_file())
        helper_names = (
            "progress-facets.js", "pagination.js", "table-widths.js", "filter-presentation.js",
            "filter-events.js", "presentation.js", "feedback.js", "requests-capabilities.js",
            "navigation-history.js", "navigation-shell.js", "module-navigation.js",
        )
        script_paths = [path for path, _ in parser.scripts]
        entry_path = "/static/js/shared/common.js"
        helpers = script_paths[script_paths.index(metadata_path) + 1:script_paths.index(entry_path)]
        self.assertEqual(helpers, [f"/static/js/shared/common/{name}" for name in helper_names])
        for path, attributes in parser.scripts:
            with self.subTest(script=path):
                self.assertTrue((Path(app.static_folder) / path.removeprefix("/static/")).is_file())
                self.assertNotIn("defer", attributes)
                self.assertNotIn("async", attributes)
                self.assertNotIn("type", attributes)
        self.assertIn("/static/js/pages/config/page.js", paths)
        account_helpers = [
            "action-context", "runtime-status", "tooltip", "plan-quota",
            "promotion-results", "promotion-display", "status-actions", "detail-markup",
            "presentation-adapter", "live-log", "action-wrappers", "action-dispatch",
        ]
        account_order = ["/static/js/shared/account-query.js"] + [
            f"/static/js/pages/accounts/legacy/{name}.js" for name in account_helpers
        ] + [
            "/static/js/pages/accounts/page.js",
            "/static/js/pages/accounts/mount-dependencies.js",
            "/static/js/pages/accounts/bridge.js",
        ]
        self.assertEqual(
            [path for path in ordered_paths if path in account_order], account_order,
        )
        for path in account_order:
            self.assertTrue((Path(app.static_folder) / path.removeprefix("/static/")).is_file(), path)
        versions = {tuple(parse_qs(urlsplit(url).query).get("v", [])) for url in parser.urls}
        self.assertEqual(len(versions), 1)
        version = next(iter(versions))
        self.assertEqual(len(version), 1)
        self.assertRegex(version[0], r"^[0-9a-f]{20}$")
        self.assertEqual(version[0], page_asset_version(app))

    def test_task_center_bundle_has_no_unreferenced_orphan_chunks(self):
        import re

        bundle_dir = Path(__file__).resolve().parents[2] / "webui" / "static" / "task-center"
        entries = {
            "accounts.js", "bulk.js", "codex.js", "config.js",
            "dashboard.js", "email.js", "proxy.js",
            "registration.js", "sales.js", "task-center.js", "teams.js",
            "task-center.css",
        }
        all_assets = {
            path.name
            for path in bundle_dir.iterdir()
            if path.is_file() and path.suffix in {".js", ".css"}
        }
        missing_entries = sorted(entries - all_assets)
        self.assertEqual(missing_entries, [], f"缺少入口构建产物: {missing_entries}")

        visited = set(entries)
        queue = sorted(entries)
        import_pattern = re.compile(r"""["']\./([^"']+\.(?:js|css))["']""")
        while queue:
            name = queue.pop()
            text = (bundle_dir / name).read_text(encoding="utf-8", errors="ignore")
            for match in import_pattern.finditer(text):
                dependency = match.group(1)
                if dependency in all_assets and dependency not in visited:
                    visited.add(dependency)
                    queue.append(dependency)

        orphans = sorted(all_assets - visited)
        self.assertEqual(orphans, [], f"webui/static/task-center 存在未引用孤儿产物: {orphans}")
