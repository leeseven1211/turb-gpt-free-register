"""配置来源、非敏感快照与热加载回滚契约。"""
import json
import os
import unittest
from unittest.mock import patch

import config
from config import env_loader
from config import schema as config_schema
from config.schema import (
    CONFIG_SCHEMA,
    build_non_sensitive_snapshot,
    effective_config_metadata,
    non_sensitive_snapshot,
    publish_config_snapshot,
)


class ConfigSnapshotSchemaTests(unittest.TestCase):
    def test_effective_metadata_reports_default_and_env_sources(self):
        with patch.object(config_schema, "_PUBLISHED_SNAPSHOT", None), patch(
            "config.env_loader.read_env_file", return_value={}
        ), patch.dict(os.environ, {}, clear=True):
            defaults = {
                item["key"]: item
                for item in effective_config_metadata()
            }
            self.assertEqual(3, defaults["GLOBAL_TASK_WORKERS"]["value"])
            self.assertEqual("default", defaults["GLOBAL_TASK_WORKERS"]["source"])

        with patch.object(config_schema, "_PUBLISHED_SNAPSHOT", None), patch(
            "config.env_loader.read_env_file", return_value={}
        ), patch.dict(os.environ, {"GLOBAL_TASK_WORKERS": "7"}, clear=True):
            values = {
                item["key"]: item
                for item in effective_config_metadata()
            }
            self.assertEqual(7, values["GLOBAL_TASK_WORKERS"]["value"])
            self.assertEqual("env", values["GLOBAL_TASK_WORKERS"]["source"])
            self.assertEqual("GLOBAL_TASK_WORKERS", values["GLOBAL_TASK_WORKERS"]["source_key"])

    def test_secret_metadata_and_snapshot_never_contain_secret_value(self):
        secret = "schema-test-secret-do-not-return"
        with patch.object(config_schema, "_PUBLISHED_SNAPSHOT", None), patch(
            "config.env_loader.read_env_file", return_value={}
        ), patch.dict(os.environ, {"ROXY_API_TOKEN": secret}, clear=True):
            metadata = effective_config_metadata()
            token = next(item for item in metadata if item["key"] == "ROXY_API_TOKEN")
            self.assertEqual("", token["value"])
            self.assertTrue(token["configured"])
            self.assertNotIn("default", token)
            self.assertNotIn(secret, json.dumps(metadata, ensure_ascii=False))

            snapshot = non_sensitive_snapshot()
            self.assertNotIn("ROXY_API_TOKEN", snapshot.values)
            self.assertNotIn(secret, json.dumps(snapshot.as_dict(), ensure_ascii=False))

    def test_snapshot_is_immutable_and_published_as_one_versioned_object(self):
        with patch.object(config_schema, "_PUBLISHED_SNAPSHOT", None), patch(
            "config.env_loader.read_env_file", return_value={}
        ), patch.dict(os.environ, {"GLOBAL_TASK_WORKERS": "9"}, clear=True):
            candidate = build_non_sensitive_snapshot(strict=True)
            published = publish_config_snapshot(candidate)
            current = non_sensitive_snapshot()

            self.assertIs(published, current)
            self.assertEqual(0, current.revision)
            self.assertEqual(9, current["GLOBAL_TASK_WORKERS"])
            self.assertEqual("env", current.sources["GLOBAL_TASK_WORKERS"])
            self.assertNotIn("PROXY_POOL", current.values)
            with self.assertRaises(TypeError):
                current.values["GLOBAL_TASK_WORKERS"] = 1
            with self.assertRaises(TypeError):
                current.sources["GLOBAL_TASK_WORKERS"] = "default"
            with self.assertRaises(AttributeError):
                current.revision = 99

    def test_config_metadata_distinguishes_published_and_pending_environment(self):
        with patch.object(config_schema, "_PUBLISHED_SNAPSHOT", None), patch(
            "config.env_loader.read_env_file", return_value={}
        ), patch.dict(os.environ, {"GLOBAL_TASK_WORKERS": "3"}, clear=True):
            initial = {
                item["key"]: item
                for item in effective_config_metadata()
            }["GLOBAL_TASK_WORKERS"]
            self.assertEqual(3, initial["value"])
            self.assertEqual(3, initial["configured_value"])
            self.assertFalse(initial["pending_reload"])

            os.environ["GLOBAL_TASK_WORKERS"] = "9"
            pending = {
                item["key"]: item
                for item in effective_config_metadata()
            }["GLOBAL_TASK_WORKERS"]

        self.assertEqual(3, pending["published_effective_value"])
        self.assertEqual("env", pending["published_effective_source"])
        self.assertEqual("GLOBAL_TASK_WORKERS", pending["source_key"])
        self.assertEqual("GLOBAL_TASK_WORKERS", pending["configured_source_key"])
        self.assertEqual(3, pending["value"])
        self.assertEqual(9, pending["configured_value"])
        self.assertEqual(initial["published_revision"], pending["published_revision"])
        self.assertTrue(pending["pending_reload"])

    def test_non_sensitive_snapshot_redacts_proxy_and_provider_baits(self):
        expected_sensitive = {
            "PROXY_POOL",
            "PROXY_711_API_URL",
            "PROXY_1024_API_URL",
            "ROXY_API_TOKEN",
            "EMAIL_BUTLER_API_KEY",
            "GPTMAIL_API_KEY",
            "CLOUDFLARE_API_KEY",
            "CLOUDFLARE_SIGNAL_API_KEY",
            "CLOUDFLARE_CUSTOM_AUTH",
            "MAIL_NEST_API_KEY",
            "CLOUDMAIL_AUTH_TOKEN",
            "ICLOUD_HME_API_TOKEN",
            "ICLOUD_HME_FORWARD_IMAP_PASSWORD",
            "SUB2API_API_KEY",
            "CPA_MANAGEMENT_KEY",
            "SMS_API_KEY",
            "H_ADMIN_AUTH_CODE",
            "L_ADMIN_AUTH_CODE",
        }
        self.assertTrue(
            expected_sensitive.issubset(
                {field.key for field in CONFIG_SCHEMA.fields if field.secret}
            )
        )
        retired_proxy_keys = {"ACCOUNT_ACTION_PROXY", "PLAN_CHECK_PROXY"}
        self.assertTrue(retired_proxy_keys.isdisjoint(CONFIG_SCHEMA.keys()))
        bait_values = {
            key: f"https://user:schema-bait-{key}@proxy.example.test:443"
            for key in retired_proxy_keys
        }
        for field in CONFIG_SCHEMA.fields:
            if not field.secret:
                continue
            bait = f"schema-bait-{field.key}"
            bait_values[field.key] = (
                f"https://user:{bait}@proxy.example.test:443"
                if field.type == "list_str_multiline"
                or field.key in {"PROXY_1024_API_URL", "PROXY_711_API_URL"}
                else bait
            )
        bait_values["PROXY_POOL"] = "https://user:schema-bait-proxy-pool@proxy.example.test:443"

        snapshot = build_non_sensitive_snapshot(bait_values, strict=True)
        serialized = json.dumps({
            "revision": snapshot.revision,
            "values": snapshot.as_dict(),
            "sources": dict(snapshot.sources),
        }, ensure_ascii=False, sort_keys=True)
        self.assertNotIn("schema-bait-", serialized)
        for value in bait_values.values():
            self.assertNotIn(value, serialized)
        for key in bait_values:
            self.assertNotIn(key, snapshot.values)

    def test_reload_failure_restores_modules_without_global_env_clear(self):
        import config.browser as browser
        import config.openai_protocol as openai_protocol

        before_browser = dict(browser.__dict__)
        before_protocol = dict(openai_protocol.__dict__)
        calls = []

        def fake_reload(module):
            calls.append(module.__name__)
            module._schema_test_partial = True
            if len(calls) == 2:
                raise RuntimeError("simulated reload failure")
            return module

        with patch.dict(os.environ, {"UNRELATED_THREAD_ENV": "keep"}, clear=True), patch(
            "config.env_loader.load_env"
        ), patch.object(config, "_RELOADABLE_SUBMODULES", (
            "config.browser", "config.openai_protocol"
        )), patch.object(config._importlib, "reload", side_effect=fake_reload), patch.object(
            config, "_refresh_top_level_constants"
        ):
            with self.assertRaises(RuntimeError):
                config.reload_all()

            self.assertEqual("keep", os.environ["UNRELATED_THREAD_ENV"])
            self.assertNotIn("_schema_test_partial", browser.__dict__)
            self.assertNotIn("_schema_test_partial", openai_protocol.__dict__)
            self.assertEqual(before_browser, browser.__dict__)
            self.assertEqual(before_protocol, openai_protocol.__dict__)

    def test_environment_restore_skips_concurrent_unrelated_key(self):
        before = {"CONFIG_KEY": "old"}
        expected = {"CONFIG_KEY": "new"}
        with patch.dict(os.environ, {"CONFIG_KEY": "new", "CONCURRENT_KEY": "keep"}, clear=True):
            env_loader.restore_environment(before, expected)
            self.assertEqual("old", os.environ["CONFIG_KEY"])
            self.assertEqual("keep", os.environ["CONCURRENT_KEY"])
