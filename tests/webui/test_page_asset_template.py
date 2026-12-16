import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from webui.assets import page_asset_version


class PageAssetTemplateTests(unittest.TestCase):
    def test_rendered_index_versions_all_linked_static_assets_together(self):
        import re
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
                    if name in {"src", "href"} and value:
                        if urlsplit(value).path.startswith("/static/"):
                            self.urls.append(value)

        app = create_app(auth_code="asset-test")
        parser = Elements()
        response = app.test_client().get("/", headers={"X-Auth-Code": "asset-test"})
        self.assertEqual(response.status_code, 200)
        parser.feed(response.get_data(as_text=True))

        self.assertEqual(len(parser.scripts), 1)
        entry_path, entry_attrs = parser.scripts[0]
        self.assertEqual(entry_attrs.get("type"), "module")
        self.assertTrue(entry_path.startswith("/static/console/assets/"))

        hashed_urls = []
        query_versioned_urls = []
        for url in parser.urls:
            path = urlsplit(url).path
            self.assertFalse(path.startswith("/static/js/"), url)
            self.assertFalse(path.startswith("/static/task-center/"), url)
            self.assertFalse(path.startswith("/static/css/"), url)
            disk_path = Path(app.static_folder) / path.removeprefix("/static/")
            self.assertTrue(disk_path.is_file(), path)
            if path.startswith("/static/console/assets/"):
                hashed_urls.append(path)
            else:
                query_versioned_urls.append(url)

        self.assertTrue(hashed_urls)
        for path in hashed_urls:
            self.assertRegex(path, r"-[A-Za-z0-9_-]{8,}\.(?:js|css)$")

        self.assertTrue(query_versioned_urls)
        versions = {tuple(parse_qs(urlsplit(url).query).get("v", [])) for url in query_versioned_urls}
        self.assertEqual(len(versions), 1)
        version = next(iter(versions))
        self.assertEqual(len(version), 1)
        self.assertRegex(version[0], r"^[0-9a-f]{20}$")
        self.assertEqual(version[0], page_asset_version(app))

    def test_console_bundle_has_no_unreferenced_orphan_chunks(self):
        import json

        console_dir = Path(__file__).resolve().parents[2] / "webui" / "static" / "console"
        manifest_path = console_dir / "manifest.json"
        self.assertTrue(manifest_path.is_file(), "缺少统一控制台 Vite 清单 webui/static/console/manifest.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertIn("index.html", manifest)
        entry = manifest["index.html"]
        self.assertTrue(entry.get("isEntry"))

        referenced: set[str] = set()
        for chunk in manifest.values():
            if not isinstance(chunk, dict):
                continue
            file_rel = chunk.get("file")
            if isinstance(file_rel, str) and file_rel:
                self.assertTrue((console_dir / file_rel).is_file(), file_rel)
                referenced.add(file_rel)
            for css_rel in chunk.get("css") or []:
                self.assertTrue((console_dir / css_rel).is_file(), css_rel)
                referenced.add(css_rel)

        actual = {
            path.relative_to(console_dir).as_posix()
            for path in (console_dir / "assets").rglob("*")
            if path.is_file() and path.suffix in {".js", ".css"}
        }
        orphans = sorted(actual - referenced)
        self.assertEqual(orphans, [], f"webui/static/console 存在未引用孤儿产物: {orphans}")

        # 验证 11 个领域组件与任务诊断短语字典保持独立懒加载分块，未打入首屏静态 imports。
        entry_imports = set(entry.get("imports") or [])
        expected_lazy = (
            "src/features/dashboard/DashboardPage.vue",
            "src/features/registration/RegistrationPage.vue",
            "src/features/accounts/AccountsPageShell.vue",
            "src/features/sales/SalesPage.vue",
            "src/features/tasks/TaskCenter.vue",
            "src/features/teams/TeamsPageShell.vue",
            "src/features/bulk/BulkPageShell.vue",
            "src/features/codex/CodexCredentials.vue",
            "src/features/email/EmailPageShell.vue",
            "src/features/proxy/ProxyTrafficPage.vue",
            "src/features/config/ConfigPage.vue",
        )
        for key in expected_lazy:
            self.assertIn(key, manifest, key)
            self.assertNotIn(key, entry_imports, key)
        diag_chunks = [k for k in manifest if "diagnostic" in k.lower() and k.endswith(".json")]
        self.assertTrue(diag_chunks)
        for key in diag_chunks:
            self.assertNotIn(key, entry_imports, key)
