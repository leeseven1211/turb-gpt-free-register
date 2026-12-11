# -*- coding: utf-8 -*-

from tests.support_pg import PostgresTestCase
from tests.webui.dashboard_api_fixture import DashboardApiFixture


class DashboardModuleHostTests(DashboardApiFixture, PostgresTestCase):
    def test_frontend_static_assets_are_referenced_and_served(self):
        assets = self.MODERN_ASSETS + (
            "css/shared/ui-foundation.css",
            "css/pages/login.css",
            "js/pages/proxy/traffic.js",
            "js/pages/login/page.js",
        )
        for asset in assets:
            response = self.client.get(f"/static/{asset}")
            try:
                self.assertEqual(response.status_code, 200, asset)
            finally:
                response.close()

        modern = self.client.get("/", headers=self.headers).get_data(as_text=True)
        login = self.client.get("/login").get_data(as_text=True)
        self.assertIn("/static/js/shared/common.js", modern)
        self.assertIn("/static/js/pages/proxy/traffic.js", modern)
        self.assertIn("/static/js/pages/login/page.js", login)

    def test_previous_ui_preferences_open_the_current_interface(self):
        self.client.set_cookie("ui_mode", "legacy")
        for path in ("/", "/?ui=legacy", "/?ui=modern"):
            with self.subTest(path=path):
                response = self.client.get(path, headers=self.headers)
                self.assertEqual(response.status_code, 200)
                html = response.get_data(as_text=True)
                self.assertIn('class="app-sidebar"', html)
                self.assertIn("/static/js/shared/common.js", html)
                self.assertNotIn("/static/js/legacy/", html)
                self.assertNotIn("ui_mode=", " ".join(response.headers.getlist("Set-Cookie")))

    def test_accounts_has_one_versioned_lazy_mount_and_dedicated_hosts(self):
        from html.parser import HTMLParser
        from urllib.parse import parse_qs, urlsplit

        class Elements(HTMLParser):
            def __init__(self):
                super().__init__()
                self.nodes = []

            def handle_starttag(self, tag, attrs):
                self.nodes.append((tag, dict(attrs)))

        response = self.client.get("/", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        parser = Elements()
        parser.feed(response.get_data(as_text=True))
        for host in ("accounts-list-root", "accountDetailHost",
                     "accountRegistrationReceiptHost", "accountC2aReceiptHost", "accountC2aConfirmHost"):
            self.assertEqual(sum(attrs.get("id") == host for _, attrs in parser.nodes), 1, host)
        root = next(attrs for _, attrs in parser.nodes if attrs.get("id") == "accounts-list-root")
        versions = []
        for attribute, expected_path in (
            ("data-module-url", "/static/task-center/accounts.js"),
            ("data-style-url", "/static/task-center/task-center.css"),
        ):
            url = urlsplit(root[attribute])
            self.assertEqual(url.path, expected_path)
            version = parse_qs(url.query).get("v", [""])[0]
            self.assertTrue(version)
            versions.append(version)
        scripts = [attrs.get("src", "") for tag, attrs in parser.nodes if tag == "script"]
        account_scripts = [url for url in scripts if urlsplit(url).path in (
            "/static/js/pages/accounts/page.js", "/static/js/pages/accounts/bridge.js")]
        self.assertEqual([urlsplit(url).path for url in account_scripts], [
            "/static/js/pages/accounts/page.js", "/static/js/pages/accounts/bridge.js"])
        for url in account_scripts:
            versions.append(parse_qs(urlsplit(url).query).get("v", [""])[0])
            with self.client.get(url) as asset:
                self.assertEqual(asset.status_code, 200, url)
        self.assertEqual(len(set(versions)), 1)
        self.assertFalse(any(urlsplit(url).path == "/static/task-center/accounts.js" for url in scripts))
        ids = {attrs.get("id") for _, attrs in parser.nodes}
        self.assertTrue({"accountsBodyV2", "accountsToolbarV2", "pager-accounts-v2", "accountDetailDrawer"}.isdisjoint(ids))

    def test_codex_credentials_has_one_versioned_lazy_mount_without_legacy_state(self):
        from html.parser import HTMLParser
        from urllib.parse import parse_qs, urlsplit

        class Elements(HTMLParser):
            def __init__(self):
                super().__init__()
                self.nodes = []

            def handle_starttag(self, tag, attrs):
                self.nodes.append((tag, dict(attrs)))

        response = self.client.get("/", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        parser = Elements()
        parser.feed(response.get_data(as_text=True))
        roots = [attrs for _, attrs in parser.nodes if attrs.get("id") == "codex-credentials-root"]
        self.assertEqual(len(roots), 1)
        root = roots[0]
        for attribute, expected_path in (
            ("data-module-url", "/static/task-center/codex.js"),
            ("data-style-url", "/static/task-center/task-center.css"),
        ):
            url = urlsplit(root[attribute])
            self.assertEqual(url.path, expected_path)
            self.assertTrue(parse_qs(url.query).get("v", [""])[0])
        scripts = [attrs.get("src", "") for tag, attrs in parser.nodes if tag == "script"]
        bridges = [url for url in scripts if urlsplit(url).path == "/static/js/pages/codex/page.js"]
        self.assertEqual(len(bridges), 1)
        self.assertTrue(parse_qs(urlsplit(bridges[0]).query).get("v", [""])[0])
        # A module URL on the root is inert until the bridge activates the page.
        self.assertFalse(any(urlsplit(url).path == "/static/task-center/codex.js" for url in scripts))
        ids = {attrs.get("id") for _, attrs in parser.nodes}
        self.assertNotIn("codexBodyV2", ids)
        self.assertNotIn("codexToolbarV2", ids)
        self.assertNotIn("pager-codex-v2", ids)
        html = self._modern_page_source(response)
        for name in ("CODEX_SELECTED", "CODEX_SHOW_ARCHIVED", "CODEX_TOTAL", "codexLoading", "codexReloadQueued"):
            self.assertNotIn(name, html)
