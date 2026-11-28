"""Roxy device capture uses only existing API data and excludes connection secrets."""
from contextlib import ExitStack, contextmanager
import json
import unittest
from unittest.mock import patch

from core.browser.roxy import client as roxy_client
from core.browser.roxy.client import RoxyBrowserClient


class RoxyDeviceCaptureTests(unittest.TestCase):
    @contextmanager
    def open_context(self, client, responses):
        calls = []

        def request(method, path, **kwargs):
            calls.append((method, path, kwargs))
            return responses.pop(0)

        with ExitStack() as stack:
            stack.enter_context(patch.multiple(
                roxy_client._cfg,
                ROXY_WORKSPACE_ID="fixture-workspace",
                ROXY_PROFILE_CREATE_PAYLOAD={
                    "os": "macOS", "osVersion": "14.1", "userAgent": "input-UA",
                    "fingerInfo": {"language": "en-US", "proxyPassword": "input-private"},
                    "cookie": "input-cookie",
                },
                ROXY_RANDOM_PROFILE_NAME_ON_CREATE=False,
                ROXY_RANDOM_OS_ON_CREATE=False,
                ROXY_DEFAULT_OS_VERSION="",
                ROXY_ONE_PROFILE_PER_ACCOUNT=True,
            ))
            stack.enter_context(patch.object(client, "request", side_effect=request))
            stack.enter_context(patch.object(roxy_client, "_wait_for_create_slot"))
            stack.enter_context(patch.object(roxy_client, "_track_created_profile"))
            stack.enter_context(patch.object(roxy_client, "_remember_profile_relay"))
            stack.enter_context(patch("core.browser.traffic.start_roxy_capture"))
            yield calls

    def test_create_and_open_capture_preserves_selected_inputs_and_api_values(self):
        client = RoxyBrowserClient(api_base="http://roxy.invalid")
        created = {"code": 0, "data": {
            "dirId": "created-profile", "os": "Windows", "userAgent": "returned-UA",
            "fingerInfo": {"webglRenderer": "Intel D3D11", "proxyPassword": "returned-private"},
            "cookie": "returned-cookie",
        }}
        opened_raw = {"code": 0, "data": {
            "debuggerAddress": "127.0.0.1:9999", "browserVersion": "149.0",
            "ws": "ws://private-connection", "proxyInfo": {"proxyPassword": "open-private"},
        }}
        with self.open_context(client, [created, opened_raw]) as calls:
            opened = client.open_profile(profile_id="", data_saver_flow="registration")

        self.assertEqual([item[1] for item in calls], ["/browser/create", "/browser/open"])
        capture = getattr(opened, "device_capture", None)
        self.assertEqual(capture, {
            "profile_id": "created-profile",
            "request_input": {
                "os": "macOS", "osVersion": "14.1", "userAgent": "input-UA",
                "fingerInfo": {"language": "en-US"},
            },
            "api_returned": {
                "create": {"data": {
                    "os": "Windows", "userAgent": "returned-UA",
                    "fingerInfo": {"webglRenderer": "Intel D3D11"},
                }},
                "open": {"data": {"browserVersion": "149.0"}},
            },
        })
        created["data"]["fingerInfo"]["webglRenderer"] = "mutated-later"
        self.assertEqual(capture["api_returned"]["create"]["data"]["fingerInfo"]["webglRenderer"], "Intel D3D11")
        for secret in ("input-private", "input-cookie", "returned-private", "returned-cookie",
                       "private-connection", "open-private", "debuggerAddress"):
            self.assertNotIn(secret, json.dumps(capture))
        self.assertIs(opened.raw, opened_raw)

    def test_reused_profile_keeps_returned_empty_values_without_inventing_inputs(self):
        client = RoxyBrowserClient(api_base="http://roxy.invalid")
        with self.open_context(client, [{"data": {
            "debuggerAddress": "127.0.0.1:9999", "userAgent": "", "osVersion": None,
        }}]) as calls:
            opened = client.open_profile(profile_id="existing-profile", data_saver_flow="registration")
        self.assertEqual([item[1] for item in calls], ["/browser/open"])
        self.assertEqual(getattr(opened, "device_capture", None), {
            "profile_id": "existing-profile",
            "request_input": {},
            "api_returned": {"open": {"data": {"userAgent": "", "osVersion": None}}},
        })

    def test_create_capture_is_not_shared_between_client_instances(self):
        first = RoxyBrowserClient(api_base="http://roxy.invalid")
        with self.open_context(first, [{"data": {"dirId": "same-profile", "os": "Windows"}}]):
            self.assertEqual(first.create_profile(), "same-profile")
        second = RoxyBrowserClient(api_base="http://roxy.invalid")
        with self.open_context(second, [{"data": {"debuggerAddress": "127.0.0.1:9999"}}]):
            opened = second.open_profile(profile_id="same-profile", data_saver_flow="registration")
        self.assertEqual(getattr(opened, "device_capture", None), {
            "profile_id": "same-profile", "request_input": {}, "api_returned": {"open": {}},
        })
