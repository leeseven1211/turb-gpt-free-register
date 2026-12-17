"""原远端分组优先，仅明确无分组时使用配置中的上传分组。"""
from unittest import TestCase
from unittest.mock import Mock, patch

from core.integrations.sub2api import client


class Sub2ApiGroupPreservationTests(TestCase):
    def setUp(self):
        self.auth = {
            "email": "groups@example.test", "account_id": "fixture-workspace", "user_id": "fixture-member",
            "access_token": "fixture-new-at", "refresh_token": "fixture-new-rt",
        }
        self.remote = {
            "id": 41, "platform": "openai", "type": "oauth", "status": "error",
            "credentials": {**self.auth, "access_token": "fixture-old-at"}, "group_ids": [16, 18],
        }
        self.options = {"group_ids": [4, 7], "priority": 0}
        config = client._ClientConfig(
            base="https://sub2.example", headers={}, timeout=12, options=self.options,
            backend_identity="group-fixture-backend",
        )
        self.enterContext(patch.object(client, "_capture_config", return_value=config))

    @staticmethod
    def response(data):
        return Mock(status_code=200, json=Mock(return_value={"code": 0, "data": data}), text="fixture-response")

    def update_payload(self, remote):
        with (
            patch.object(client.requests, "get", return_value=self.response(remote)) as get,
            patch.object(client.requests, "put", return_value=self.response({})) as put,
            patch.object(client.requests, "post", return_value=self.response({})) as post,
        ):
            result = client.update_and_enable_configured_account(self.auth, 41)
        self.assertTrue(result["enabled"])
        self.assertEqual((1, 1, 2), (get.call_count, put.call_count, post.call_count))
        payload = put.call_args.kwargs["json"]
        self.assertEqual(0, payload["priority"])
        self.assertEqual("fixture-new-at", payload["credentials"]["access_token"])
        return payload

    def test_fixed_target_keeps_all_supported_existing_group_representations(self):
        shapes = (
            {"group_ids": [16, 18]},
            {"account_groups": [{"group_id": 16}, {"group_id": 18}]},
            {"groups": [{"id": 16}, {"id": 18}]},
            {"group_ids": [], "account_groups": [{"group_id": 16}]},
        )
        for shape in shapes:
            with self.subTest(shape=shape):
                remote = {key: value for key, value in self.remote.items() if key != "group_ids"}
                payload = self.update_payload({**remote, **shape})
                self.assertNotIn("group_ids", payload)
                self.assertNotIn("confirm_mixed_channel_risk", payload)

    def test_fixed_target_uses_configured_groups_when_remote_explicitly_has_none(self):
        shapes = ({"group_ids": []}, {"account_groups": []}, {"groups": []})
        for shape in shapes:
            with self.subTest(shape=shape):
                remote = {key: value for key, value in self.remote.items() if key != "group_ids"}
                payload = self.update_payload({**remote, **shape})
                self.assertEqual([4, 7], payload["group_ids"])
                self.assertTrue(payload["confirm_mixed_channel_risk"])

    def test_fixed_target_does_not_assume_missing_or_invalid_group_metadata_is_empty(self):
        shapes = ({}, {"group_ids": None}, {"group_ids": ["unknown"]}, {"groups": [{}]})
        for shape in shapes:
            with self.subTest(shape=shape):
                remote = {key: value for key, value in self.remote.items() if key != "group_ids"}
                self.assertNotIn("group_ids", self.update_payload({**remote, **shape}))

    def test_existing_identity_upload_keeps_remote_groups_for_manual_and_automatic_sync(self):
        for upload in (client.upload_configured_codex_oauth_credential,
                       client.upload_and_enable_configured_codex_oauth_credential):
            with (
                self.subTest(upload=upload.__name__),
                patch.object(client.requests, "get", side_effect=[
                    self.response({"items": [self.remote], "pages": 1}), self.response(self.remote),
                ]),
                patch.object(client.requests, "put", return_value=self.response({})) as put,
                patch.object(client.requests, "post", return_value=self.response({})),
            ):
                self.assertEqual(41, upload(self.auth)["sub2api_account_id"])
                self.assertNotIn("group_ids", put.call_args.kwargs["json"])

    def test_first_import_uses_configured_groups_without_reassigning_after_remote_readback(self):
        created = {**self.remote, "group_ids": [99]}
        imported = {"total": 1, "created": 1, "updated": 0, "failed": 0, "skipped": 0,
                    "items": [{"index": 1, "action": "created", "account_id": 41}]}

        def post_response(url, **_kwargs):
            return self.response(imported if url.endswith("/import/codex-session") else {})

        with (
            patch.object(client.requests, "get", side_effect=[
                self.response({"items": [], "pages": 1}), self.response(created),
            ]) as get,
            patch.object(client.requests, "put", return_value=self.response({})) as put,
            patch.object(client.requests, "post", side_effect=post_response) as post,
        ):
            result = client.upload_and_enable_configured_codex_oauth_credential(self.auth)
        self.assertEqual(1, result["created"])
        self.assertEqual([4, 7], post.call_args_list[0].kwargs["json"]["group_ids"])
        self.assertNotIn("group_ids", put.call_args.kwargs["json"])
        self.assertEqual((2, 1, 3), (get.call_count, put.call_count, post.call_count))
