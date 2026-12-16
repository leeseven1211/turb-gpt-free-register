# -*- coding: utf-8 -*-
from webui.app import create_app
from tests.webui.host_source_support import rendered_script_assets, rendered_style_assets


class DashboardApiFixture:
    MODERN_ASSETS = (
        "css/shell.css",
        "css/shared/ui-foundation.css",
        "css/pages/bulk.css",
        "css/pages/bulk-report.css",
        "css/pages/config.css",
        "css/pages/task-detail.css",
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
        html = response.get_data(as_text=True)
        styles = rendered_style_assets(html)
        scripts = rendered_script_assets(html)
        return self._page_source(response, (*styles, *scripts))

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
