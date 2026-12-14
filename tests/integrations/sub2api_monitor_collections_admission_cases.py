"""MonitorLoginMaterialTests：admission 场景，沿用原测试类收集与夹具。"""


class Sub2ApiMonitorCollectionsAdmissionCases:
    def test_whitespace_extra_password_falls_back_to_saved_account_password(self):
        from core.integrations.sub2api.monitor_collections import password

        self.assertEqual(password({"extra_json": {"account_password": "  "}, "login_password": "fallback"}), "fallback")
