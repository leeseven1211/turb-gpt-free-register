"""Gateway 调度的独立主题回归。"""
from __future__ import annotations
from unittest.mock import patch


class DispatcherConfigCases:
    def test_schema_config_snapshot_object_is_consumed_without_defining_config(self):
        from core.codex import operation_service as codex_operation_service
        from config import schema

        snapshot = schema.ConfigSnapshot(
            values={
                "CODEX_OAUTH_DRIVER": "same_as_registration",
                "REGISTRATION_DRIVER": "RoxyBrowser",
                "CODEX_AUTH_URL_SOURCE": "CPA",
                "SMS_PROVIDER": "L",
                "SMS_COUNTRY": "10",
                "ACCOUNT_ACTION_PROXY_MODE": "provider:1024proxy",
                "ACCOUNT_PASSWORD_PROXY_MODE": "direct",
                "ACCOUNT_2FA_PROXY_MODE": "registration",
                "ACCOUNT_PLAN_CHECK_PROXY_MODE": "direct",
                "ACCOUNT_LIVE_CHECK_PROXY_MODE": "direct",
                "ACCOUNT_REFRESH_AT_PROXY_MODE": "registration",
                "ACCOUNT_CODEX_PROXY_MODE": "registration",
                "UNRELATED_GLOBAL_SETTING": "must-not-persist",
                "NESTED_UNRELATED": {"secretish": "no"},
            },
            sources={
                "CODEX_OAUTH_DRIVER": "config.codex",
                "UNRELATED_GLOBAL_SETTING": "config.other",
            },
            revision=17,
        )
        # Patch the real provider on the already-imported package. Replacing
        # only sys.modules leaves config.schema pointing at its cached module
        # and can silently exercise live defaults instead of this fixture.
        with (
            patch.object(codex_operation_service, "_CONFIG_SNAPSHOT_PROVIDER", None),
            patch.object(schema, "non_sensitive_snapshot", return_value=snapshot),
        ):
            result = codex_operation_service._config_snapshot()

        self.assertEqual("roxybrowser", result["oauth_driver"])
        self.assertEqual("cpa", result["auth_source"])
        self.assertEqual("l", result["sms_provider"])
        self.assertEqual("10", result["sms_country"])
        self.assertEqual("provider:1024proxy", result["account_proxy_mode"])
        self.assertEqual("direct", result["account_proxy_modes"]["password"])
        self.assertEqual(17, result["config_snapshot_revision"])
        self.assertNotIn("sources", result)
        self.assertNotIn("UNRELATED_GLOBAL_SETTING", result)
        self.assertNotIn("NESTED_UNRELATED", result)
        self.assertNotIn("config_snapshot_version", result)


    def test_open_source_registration_drivers_resolve_to_supported_codex_snapshot_drivers(self):
        from core.codex import operation_service as codex_operation_service

        for registration_driver, oauth_driver in (("roxy_oss", "roxy"), ("protocol_oss", "protocol")):
            with self.subTest(driver=registration_driver):
                result = codex_operation_service._project_config_snapshot({
                    "CODEX_OAUTH_DRIVER": "same_as_registration",
                    "REGISTRATION_DRIVER": registration_driver,
                }, 17)
                self.assertEqual(oauth_driver, result["oauth_driver"])
                explicit = codex_operation_service._project_config_snapshot({
                    "CODEX_OAUTH_DRIVER": "protocol",
                    "REGISTRATION_DRIVER": registration_driver,
                }, 17)
                self.assertEqual("protocol", explicit["oauth_driver"])


    def test_legacy_codex_snapshot_resolves_open_source_roxy_without_persisting_unsupported_driver(self):
        from core.codex import operation_service as codex_operation_service

        with patch("config.codex.CODEX_OAUTH_DRIVER", "same_as_registration"), patch(
            "config.roxybrowser.REGISTRATION_DRIVER", "roxy_oss"
        ):
            result = codex_operation_service._legacy_config_snapshot()

        self.assertEqual("roxy", result["oauth_driver"])


    def test_codex_following_open_source_roxy_dispatches_browser_oauth(self):
        from core.codex import oauth as codex_oauth

        expected = {"ok": True, "status": "success"}
        with (
            patch("config.codex.CODEX_OAUTH_DRIVER", "same_as_registration"),
            patch("config.roxybrowser.REGISTRATION_DRIVER", "roxy_oss"),
            patch("core.codex.roxy.oauth.run_roxy_codex_oauth", return_value=expected) as roxy,
            patch.object(codex_oauth, "BrowserSession") as protocol_session,
        ):
            result = codex_oauth.run_codex_oauth("test@example.test", proxy="", force=True)

        self.assertEqual(result, expected)
        self.assertEqual(roxy.call_args.args, ("test@example.test",))
        protocol_session.assert_not_called()
