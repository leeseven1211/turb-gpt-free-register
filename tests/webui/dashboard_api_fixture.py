# -*- coding: utf-8 -*-
from pathlib import Path

from webui.app import create_app
from tests.webui.host_source_support import rendered_script_assets


class DashboardApiFixture:
    MODERN_COMMON_JS = Path(__file__).resolve().parents[2] / "webui/static/js/shared/common.js"

    MODERN_JOBS_JS = Path(__file__).resolve().parents[2] / "webui/static/js/pages/registration/page.js"

    MODERN_ASSETS = (
        "css/shell.css",
        "js/shared/common.js",
        "js/pages/dashboard/page.js",
        "js/pages/registration/page.js",
        "js/pages/accounts/page.js",
        "js/pages/operations/page.js",
        "js/pages/accounts/email-change.js",
        "js/pages/email/page.js",
        "js/pages/codex/page.js",
        "js/pages/config/page.js",
        "js/bootstrap.js",
    )

    def setUp(self):
        self.app = create_app(auth_code="test-auth")
        self.client = self.app.test_client()
        self.headers = {"X-Auth-Code": "test-auth"}

    def _page_source(self, response, assets=()):
        source = response.get_data(as_text=True)
        for asset in assets:
            asset_response = self.client.get(f"/static/{asset}")
            try:
                self.assertEqual(asset_response.status_code, 200, asset)
                source += "\n" + asset_response.get_data(as_text=True)
            finally:
                asset_response.close()
        return source

    def _modern_page_source(self, response):
        scripts = rendered_script_assets(response.get_data(as_text=True))
        return self._page_source(response, ("css/shell.css", *scripts))

    def _local_profile(self):
        from core.storage.email.address_allocations import create_inbox_profile
        return create_inbox_profile(inbox_key='dashboard-fixture', connector='forward_butler',
            credential_ref='DASHBOARD_FIXTURE_KEY', inbox_locator={
                'api_base': 'https://butler.test/v1', 'mailbox_email': 'final@example.test'})['id']

    def _local_hme(self, email):
        # forward_butler 的本地库存必须已有已确认交接，不能仅凭 profile 算可用。
        return {'email': email, 'status': 'available', 'remote_active': True,
                'derivation_policy': {'inbox_profile_id': self._local_profile()},
                'butler_handoff': {'version': 1, 'state': 'issued', 'owner_kind': 'local_inventory',
                                   'owner_id': 'dashboard-fixture', 'acquisition_id': 'handoff:' + email,
                                   'identity_id': 'identity:' + email}}
