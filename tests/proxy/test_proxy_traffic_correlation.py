"""代理与浏览器流量的持久任务关联。"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

from core import operation_task_store
from core.browser import traffic as browser_traffic
from core.proxy import provider as proxy_provider
from core.registration import service as registration_svc
from core.storage import records as record_store
from core.storage.proxy import leases as proxy_lease_store
from tests.proxy.traffic_backend_support import ProxyTrafficCase
from webui.app import create_app


class _FakeResponse:
    text = "10.20.30.40:8080\n"

    def raise_for_status(self):
        return None



class _FakeSession:
    def get(self, *_args, **_kwargs):
        return _FakeResponse()



class ProxyTrafficCorrelationTests(ProxyTrafficCase):
    def test_run_only_auth_traffic_recovers_visible_task_without_rewriting_history(self):
        task = operation_task_store.create_runtime_task(
            task_type="token_refresh", account_id=41, email="private@example.test",
        )
        deleted = operation_task_store.create_runtime_task(
            task_type="token_refresh", account_id=43, email="deleted@example.test",
            data={"deleted_by_user": True},
        )
        now = datetime.now(timezone.utc)
        examples = (
            ("auth-run-only", "token_refresh", task["run"]["id"], None, 41),
            ("registration-run-collision", "registration", task["run"]["id"], 71, 41),
            ("wrong-task-kind", "live_check", task["run"]["id"], None, 41),
            ("wrong-account", "token_refresh", task["run"]["id"], None, 42),
            ("hidden-task", "token_refresh", deleted["run"]["id"], None, 43),
        )
        for key, purpose, run_id, job_id, account_id in examples:
            self._seed_traffic(
                summary_key=key, started_at=now, total=12, purpose=purpose,
                operation_run_id=run_id, registration_job_id=job_id, account_id=account_id,
            )
        with patch.object(operation_task_store, "get_run_task_links", create=True,
                          wraps=getattr(operation_task_store, "get_run_task_links", None)) as links:
            response = create_app(auth_code="proxy-page-auth").test_client().get(
                "/api/proxy-traffic/traffic?limit=20",
                headers={"X-Auth-Code": "proxy-page-auth"},
            )
        self.assertEqual(response.status_code, 200)
        items = {item["summary_key"]: item for item in response.get_json()["items"]}
        self.assertEqual(items["auth-run-only"]["operation_task_id"], task["id"])
        self.assertEqual(items["auth-run-only"]["operation_task_type"], "token_refresh")
        for key in ("registration-run-collision", "wrong-task-kind", "wrong-account", "hidden-task"):
            self.assertIsNone(items[key]["operation_task_id"])
        links.assert_called_once_with(sorted([task["run"]["id"], deleted["run"]["id"]]))
        rows = {row["summary_key"]: row for row in browser_traffic.list_summaries()}
        self.assertIsNone(rows["auth-run-only"]["operation_task_id"])
        self.assertNotIn("private@example.test", response.get_data(as_text=True))


    def test_roxy_capture_inherits_current_task_without_raw_auth_context(self):
        from core.operations import run_log as task_run_log
        opened = SimpleNamespace(profile_id="test", debugger_address="127.0.0.1:9222")
        with task_run_log.stage_context("browser", task_id=501, run_id=601, identifier_namespace="operation"), \
             patch.object(browser_traffic, "_new_roxy_collector"), \
             patch.object(browser_traffic, "persist_summary") as persist:
            browser_traffic.start_roxy_capture(opened, purpose="roxy_browser", operation_task_id=None)
            browser_traffic.bind_roxy_capture(opened, purpose="token_refresh", account_id=41)
            browser_traffic.finish_roxy_capture(opened)
        self.assertEqual(persist.call_args.kwargs.get("operation_task_id"), 501)
        self.assertEqual(persist.call_args.kwargs["operation_run_id"], 601)
        self.assertEqual(persist.call_args.kwargs["purpose"], "token_refresh")


    def test_explicit_other_run_never_borrows_current_task(self):
        from core.operations import run_log as task_run_log
        opened = SimpleNamespace(profile_id="test", debugger_address="127.0.0.1:9222")
        with task_run_log.stage_context("browser", task_id=501, run_id=601, identifier_namespace="operation"), \
             patch.object(browser_traffic, "_new_roxy_collector"), \
             patch.object(browser_traffic, "persist_summary") as persist:
            browser_traffic.start_roxy_capture(opened, purpose="live_check", operation_run_id=701)
            browser_traffic.finish_roxy_capture(opened)
        self.assertIsNone(persist.call_args.kwargs.get("operation_task_id"))
        self.assertEqual(persist.call_args.kwargs["operation_run_id"], 701)


    def test_registration_job_context_never_becomes_operation_task_correlation(self):
        from core.operations import run_log as task_run_log
        opened = SimpleNamespace(profile_id="test", debugger_address="127.0.0.1:9222")
        with task_run_log.stage_context("registration", task_id=501, run_id=601, identifier_namespace="registration"), \
             patch.object(browser_traffic, "_new_roxy_collector"), \
             patch.object(browser_traffic, "persist_summary") as persist:
            task_run_log.set_current_stage("network")
            browser_traffic.start_roxy_capture(opened, purpose="roxy_browser")
            browser_traffic.bind_roxy_capture(opened, purpose="registration", registration_job_id=501)
            browser_traffic.finish_roxy_capture(opened)
        self.assertIsNone(persist.call_args.kwargs.get("operation_task_id"))
        self.assertIsNone(persist.call_args.kwargs.get("operation_run_id"))
        self.assertEqual(persist.call_args.kwargs["registration_job_id"], 501)


    def test_lease_correlation_is_idempotent_and_only_adds_missing_values(self):
        self._seed_lease(lease_id="lease-correlate-1")

        self.assertTrue(
            proxy_lease_store.correlate(
                lease_id="lease-correlate-1",
                account_id=99,
                purpose="registration",
                operation_task_id=901,
                operation_run_id=902,
                registration_job_id=903,
                route_attempt_no=3,
            )
        )
        self.assertTrue(
            proxy_lease_store.correlate(
                lease_id="lease-correlate-1",
                account_id=100,
                purpose="email_change",
                operation_task_id=999,
                operation_run_id=998,
                registration_job_id=997,
                route_attempt_no=4,
            )
        )
        row = record_store.get_row_by(record_store.PROXY_LEASES, "lease_id", "lease-correlate-1")
        self.assertEqual(row["account_id"], 41)
        self.assertEqual(row["purpose"], "registration")
        self.assertEqual(row["operation_task_id"], 501)
        self.assertEqual(row["operation_run_id"], 601)
        self.assertEqual(row["registration_job_id"], 701)
        self.assertEqual(row["route_attempt_no"], 2)


    def test_provider_persists_lease_correlation_without_changing_masked_public_shape(self):
        with patch("core.proxy.provider._direct_session", return_value=_FakeSession()), patch(
            "core.proxy.provider._validate_proxy", return_value=("203.0.113.42", "US")
        ), patch("core.storage.proxy.leases.reserve_pending") as reserve, patch(
            "core.storage.proxy.leases.activate"
        ):
            with patch.multiple(
                "config.proxy",
                PROXY_1024_PERSIST_LEASES=True,
                PROXY_1024_API_TIMEOUT=5.0,
                PROXY_1024_MAX_ATTEMPTS=1,
                PROXY_1024_VALIDATE_ATTEMPTS=1,
                PROXY_1024_RECENT_TTL=0,
                PROXY_1024_ACQUIRE_INTERVAL=0.0,
                PROXY_1024_ROTATE_SESSION_TIME=False,
            ):
                lease = proxy_provider.fetch_1024_proxy(
                    api_url="https://proxy.example.test/api?type=txt",
                    protocol="http",
                    region="US",
                    validate=True,
                    job_id="registration-701",
                    account_id=41,
                    purpose="registration",
                    operation_task_id=501,
                    operation_run_id=601,
                    registration_job_id=701,
                    route_attempt_no=2,
                )

        self.assertEqual(reserve.call_args.kwargs["account_id"], 41)
        self.assertEqual(reserve.call_args.kwargs["purpose"], "registration")
        self.assertEqual(reserve.call_args.kwargs["operation_task_id"], 501)
        self.assertEqual(reserve.call_args.kwargs["operation_run_id"], 601)
        self.assertEqual(reserve.call_args.kwargs["registration_job_id"], 701)
        self.assertEqual(reserve.call_args.kwargs["route_attempt_no"], 2)
        public = lease.public_dict()
        self.assertNotEqual(public["exit_ip"], "203.0.113.42")
        self.assertNotIn("private-password", json.dumps(public))


    def test_registration_acquisition_passes_durable_correlation(self):
        captured = {}

        def acquire_proxy(**kwargs):
            captured.update(kwargs)
            return "lease"

        result = registration_svc._acquire_registration_proxy_with_retries(
            acquire_proxy=acquire_proxy,
            job_id=701,
            batch_id=None,
            batch_size=1,
            batch_workers=1,
            progress_callback=None,
            log_logger=registration_svc.logger,
            account_id=41,
            operation_task_id=501,
            operation_run_id=601,
            registration_job_id=701,
            route_attempt_no=2,
        )

        self.assertEqual(result, "lease")
        self.assertEqual(captured["purpose"], "registration")
        self.assertEqual(captured["account_id"], 41)
        self.assertEqual(captured["operation_task_id"], 501)
        self.assertEqual(captured["operation_run_id"], 601)
        self.assertEqual(captured["registration_job_id"], 701)
        self.assertEqual(captured["route_attempt_no"], 2)
