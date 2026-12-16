# -*- coding: utf-8 -*-

from pathlib import Path
from urllib.parse import urlsplit

from tests.support_pg import PostgresTestCase
from tests.webui.dashboard_api_fixture import DashboardApiFixture
from tests.webui.host_source_support import rendered_script_assets


ROOT = Path(__file__).resolve().parents[2]


class DashboardModuleHostTests(DashboardApiFixture, PostgresTestCase):
    def test_frontend_static_assets_are_referenced_and_served(self):
        for asset in self.MODERN_ASSETS:
            response = self.client.get(f"/static/{asset}")
            try:
                self.assertEqual(response.status_code, 200, asset)
            finally:
                response.close()

        modern = self.client.get("/", headers=self.headers).get_data(as_text=True)
        login = self.client.get("/login").get_data(as_text=True)
        self.assertIn('id="app"', modern)
        self.assertIn('data-auth-mode="console"', modern)
        self.assertIn('id="app"', login)
        self.assertIn('data-auth-mode="login"', login)
        for html in (modern, login):
            self.assertNotIn("/static/js/", html)
            self.assertNotIn("/static/task-center/", html)
            scripts = rendered_script_assets(html)
            self.assertEqual(len(scripts), 1)
            self.assertTrue(scripts[0].startswith("console/assets/"))
            asset_resp = self.client.get(f"/static/{scripts[0]}")
            try:
                self.assertEqual(asset_resp.status_code, 200, scripts[0])
            finally:
                asset_resp.close()

    def test_previous_ui_preferences_open_the_current_interface(self):
        self.client.set_cookie("ui_mode", "legacy")
        for path in ("/", "/?ui=legacy", "/?ui=modern"):
            with self.subTest(path=path):
                response = self.client.get(path, headers=self.headers)
                self.assertEqual(response.status_code, 200)
                html = response.get_data(as_text=True)
                self.assertIn('id="app"', html)
                self.assertIn('data-auth-mode="console"', html)
                self.assertNotIn("/static/js/", html)
                self.assertNotIn("ui_mode=", " ".join(response.headers.getlist("Set-Cookie")))

    def test_accounts_has_one_lazy_panel_host_and_dedicated_hosts(self):
        shell = (ROOT / "frontend/src/app/ConsoleShell.vue").read_text(encoding="utf-8")
        for host in ("accounts-list-root", "accountDetailHost",
                     "accountRegistrationReceiptHost", "accountC2aConfirmHost"):
            self.assertEqual(shell.count(f'id="{host}"'), 1, host)
        panel = (ROOT / "frontend/src/app/panels/AccountsPanel.vue").read_text(encoding="utf-8")
        self.assertIn("AccountsPageShell.vue", panel)
        for legacy_id in ("accountsBodyV2", "accountsToolbarV2", "pager-accounts-v2", "accountDetailDrawer"):
            self.assertNotIn(legacy_id, shell)

    def test_codex_credentials_has_one_lazy_panel_host_without_legacy_state(self):
        shell = (ROOT / "frontend/src/app/ConsoleShell.vue").read_text(encoding="utf-8")
        self.assertEqual(shell.count('id="codex-credentials-root"'), 1)
        panel = (ROOT / "frontend/src/app/panels/CodexPanel.vue").read_text(encoding="utf-8")
        self.assertIn("CodexCredentials.vue", panel)
        codex_source = "\n".join(
            p.read_text(encoding="utf-8")
            for p in (ROOT / "frontend/src/features/codex").rglob("*")
            if p.suffix in {".ts", ".vue"}
        )
        for name in ("CODEX_SELECTED", "CODEX_SHOW_ARCHIVED", "CODEX_TOTAL", "codexLoading", "codexReloadQueued"):
            self.assertNotIn(name, codex_source)
            self.assertNotIn(name, shell)
