"""浏览器 CDP 与协议流量采集的可用性与隐私。"""
from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.browser import traffic as browser_traffic
from tests.proxy.traffic_backend_support import ProxyTrafficCase


class ProxyTrafficCaptureTests(ProxyTrafficCase):
    def test_roxy_cdp_summary_aggregates_bytes_without_raw_request_content(self):
        summary = browser_traffic.summarize_cdp_events(
            [
                {
                    "kind": "http_request",
                    "request_id": "http-1",
                    "request_bytes": 10,
                    "response_bytes": 20,
                    "status": 200,
                    "finished": True,
                    "url": "https://private.example.test/should-not-persist",
                    "request_headers": {"Authorization": "secret"},
                    "response_body": "private-body",
                },
                {
                    "kind": "http_request",
                    "request_id": "http-2",
                    "request_bytes": 4,
                    "response_bytes": 0,
                    "status": 502,
                    "failed": True,
                },
                {
                    "kind": "http_request",
                    "request_id": "http-3",
                    "request_bytes": 7,
                    "response_bytes": 0,
                    "unfinished": True,
                },
                {"kind": "websocket_frame", "direction": "outgoing", "bytes": 3},
                {"kind": "websocket_frame", "direction": "incoming", "bytes": 6},
            ],
            source="roxy_cdp",
            method="cdp",
            started_at="2026-09-16T00:00:00+00:00",
            ended_at="2026-09-16T00:00:03+00:00",
        )
        browser_traffic.persist_summary(
            summary_key="traffic-roxy-1",
            summary=summary,
            proxy_lease_id="lease-page-1",
            account_id=41,
            purpose="registration",
        )

        rows = browser_traffic.list_summaries()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["upload_bytes"], 24)
        self.assertEqual(row["download_bytes"], 26)
        self.assertEqual(row["total_bytes"], 50)
        self.assertEqual(row["request_count"], 3)
        self.assertEqual(row["failed_count"], 1)
        self.assertEqual(row["unfinished_count"], 1)
        self.assertNotIn("url", row)
        self.assertNotIn("request_headers", row)
        self.assertNotIn("response_body", row)


    def test_protocol_traffic_is_explicitly_unavailable(self):
        browser_traffic.record_unavailable(
            summary_key="traffic-protocol-1",
            source="email_change",
            method="protocol",
            reason="protocol_no_browser_observation",
            operation_task_id=801,
            operation_run_id=802,
        )

        rows = browser_traffic.list_summaries()
        self.assertEqual(rows[0]["availability"], "unavailable")
        self.assertEqual(rows[0]["source"], "email_change")
        self.assertEqual(rows[0]["method"], "protocol")
        self.assertEqual(rows[0]["total_bytes"], 0)
        self.assertEqual(rows[0]["unknown_count"], 1)
        self.assertEqual(rows[0]["operation_task_id"], 801)


    def test_data_saver_blocked_request_is_not_counted_as_browser_failure(self):
        summary = browser_traffic.summarize_cdp_events([
            {
                "kind": "http_request",
                "status": 0,
                "failed": True,
                "_data_saver_blocked": True,
                "request_bytes": 0,
                "response_bytes": 0,
            },
        ])
        self.assertEqual(summary["request_count"], 1)
        self.assertEqual(summary["failed_count"], 0)


    def test_roxy_capture_reduces_live_cdp_records_without_retaining_raw_content(self):
        opened = SimpleNamespace(
            profile_id="profile-traffic-1",
            debugger_address="127.0.0.1:9222",
            traffic_capture=None,
        )
        collector = Mock()
        with patch.object(browser_traffic, "_new_roxy_collector", return_value=collector), patch.object(
            browser_traffic, "persist_summary", return_value=1,
        ) as persist:
            capture = browser_traffic.start_roxy_capture(
                opened,
                account_id=41,
                purpose="live_check",
                operation_run_id=601,
            )
            capture.record_network({
                "url": "https://private.example.test/account",
                "request_headers": {"Authorization": "Bearer secret"},
                "request_body": {"password": "private-password"},
                "response_body": "private-response",
                "encoded_data_length": 29,
                "status": 200,
            })
            capture.record({
                "kind": "websocket_frame",
                "direction": "sent",
                "payload": "private-frame",
            })
            browser_traffic.finish_roxy_capture(opened)

        collector.start.assert_called_once_with()
        collector.stop.assert_called_once_with()
        saved = persist.call_args.kwargs
        self.assertEqual(saved["account_id"], 41)
        self.assertEqual(saved["purpose"], "live_check")
        self.assertEqual(saved["operation_run_id"], 601)
        self.assertEqual(saved["summary"]["request_count"], 1)
        self.assertEqual(saved["summary"]["download_bytes"], 29)
        self.assertGreater(saved["summary"]["upload_bytes"], 0)
        encoded = json.dumps(saved, ensure_ascii=False)
        self.assertNotIn("private.example.test", encoded)
        self.assertNotIn("private-password", encoded)
        self.assertNotIn("private-response", encoded)
        self.assertNotIn("private-frame", encoded)


    def test_roxy_capture_without_debugger_persists_explicit_unavailable_row(self):
        opened = SimpleNamespace(
            profile_id="profile-no-cdp",
            debugger_address=None,
            traffic_capture=None,
        )
        with patch.object(browser_traffic, "record_unavailable", return_value=1) as unavailable:
            browser_traffic.start_roxy_capture(opened, purpose="codex_oauth")
            browser_traffic.finish_roxy_capture(opened)

        self.assertEqual(unavailable.call_args.kwargs["purpose"], "codex_oauth")
        self.assertEqual(
            unavailable.call_args.kwargs["reason"],
            "roxy_debugger_address_unavailable",
        )
