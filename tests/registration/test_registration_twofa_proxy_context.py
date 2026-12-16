"""注册链补跑账号配置时使用真实操作归属及本轮代理租约。"""
from contextlib import ExitStack
import json
import logging
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.codex import retry_service as codex_retry_service
from core.network import protocol_traffic
from core.registration import service as registration_service
from core.operations import run_log as task_run_log
from core.proxy.chain import ProxyChainRelay
from core.browser.roxy import client as roxybrowser_client


class RegistrationTwofaProxyContextTests(unittest.TestCase):
    @staticmethod
    def _successful_password_action(*_args, step_results, **_kwargs):
        def action(*_action_args, **_action_kwargs):
            step_results["password"] = {
                "ok": True, "status": "success", "password_added": True,
                "mutation_submitted": True, "remote_receipt_state": "confirmed",
            }
        return action

    def test_registration_retry_handoff_preserves_parent_context_without_running_worker(self):
        job = {"id": 31, "root_job_id": 21, "attempt_id": 41, "account_id": 44, "status": "running"}
        account = {"id": 44, "email": "unit@example.test"}
        observed = []

        def submit(*_args, **_kwargs):
            observed.append((task_run_log.current_context(), protocol_traffic.current_correlation()))
            # 模拟原生提交已持久化的关联，状态更新只负责写回终态。
            job["registration_account_task_id"] = 501
            return {"ok": True, "operation_task_id": 501, "run_id": 601, "message": "原生账号配置已入队"}

        with ExitStack() as stack:
            for name in ("_activate_job", "_deactivate_job", "_ensure_registration_run_context",
                         "_bind_progress_route_context", "_persist_job_progress", "_finish_registration_run"):
                stack.enter_context(patch.object(registration_service, name))
            stack.enter_context(patch.object(registration_service.db, "get_job", side_effect=lambda _id: dict(job)))
            stack.enter_context(patch.object(registration_service.db, "get_account", return_value=account))
            stack.enter_context(patch.object(registration_service, "_claim_job_for_worker", return_value=True))
            stack.enter_context(patch.object(registration_service.db, "finish_job_progress"))
            stack.enter_context(patch.object(
                registration_service.db, "update_job", autospec=True, side_effect=lambda _id, **fields: job.update(fields),
            ))
            stack.enter_context(patch.object(registration_service, "is_stop_requested", return_value=False))
            handoff = stack.enter_context(patch.object(registration_service, "_submit_registration_account_setup", side_effect=submit))
            worker = stack.enter_context(patch.object(codex_retry_service, "run_twofa_worker"))
            stack.enter_context(patch.object(codex_retry_service, "release"))
            stack.enter_context(patch.object(registration_service.account_task_store, "finish_task"))
            stack.enter_context(task_run_log.stage_context(
                "twofa", task_id=31, run_id=71, identifier_namespace="registration", inherit=False,
            ))
            stack.enter_context(protocol_traffic.correlation_context(
                inherit=False, proxy_lease_id="previous-registration-lease", registration_job_id=31,
            ))
            before_log = task_run_log.current_context()
            before_proxy = protocol_traffic.current_correlation()
            registration_service._run_twofa_retry_job(31, "/tmp/unit-twofa.log", "unit@example.test", 44)
            self.assertEqual(task_run_log.current_context(), before_log)
            self.assertEqual(protocol_traffic.current_correlation(), before_proxy)

        handoff.assert_called_once()
        self.assertEqual(handoff.call_args.args[0]["id"], 31)
        self.assertEqual(handoff.call_args.args[1], account)
        worker.assert_not_called()
        self.assertEqual(job["status"], "partial_success")
        self.assertEqual(job["registration_account_task_id"], 501)
        self.assertEqual(len(observed), 1)
        log_context, proxy_context = observed[0]
        self.assertEqual(log_context, before_log)
        self.assertEqual(proxy_context, before_proxy)

    def test_twofa_browser_retries_bind_current_lease_without_inheriting_registration_lease(self):
        self._check_browser_retry_leases()

    def test_explicit_retry_country_is_preserved_when_browser_rotates_proxy(self):
        self._check_browser_retry_leases(country="JP")

    def _check_browser_retry_leases(self, country=None):
        def route(lease_id):
            value = SimpleNamespace(
                proxy_url="http://route.example:8080", provider="unit", mode="pool", region="JP",
                lease=SimpleNamespace(lease_id=lease_id), release=Mock(),
            )
            value.public_dict = Mock(return_value={"proxy_mode": "pool", "network_route": "proxy"})
            return value

        routes = [route("account-lease-1"), route("account-lease-2")]
        observed = []
        persisted = []

        def browser(*_args, **_kwargs):
            correlation = protocol_traffic.current_correlation()
            observed.append(correlation)
            expected = routes[len(observed) - 1].lease.lease_id
            relay = ProxyChainRelay("http://route.example:8080", listen_port=31280)
            with patch("core.storage.proxy.leases.bind_browser_relay", side_effect=lambda **fields: (
                expected if fields.get("lease_id") == expected else None
            )) as bind:
                roxybrowser_client._remember_profile_relay("unit-profile", relay)
                persisted.append(bind.call_args.kwargs if bind.called else {})
            if len(observed) == 1:
                raise RuntimeError("net::ERR_TUNNEL_CONNECTION_FAILED")
            _kwargs["action"]()

        with tempfile.TemporaryDirectory() as tempdir, ExitStack() as stack:
            stack.enter_context(patch.object(codex_retry_service.db, "get_account_by_email", return_value={"id": 44}))
            stack.enter_context(patch.object(codex_retry_service.account_task_store, "get_task", return_value={}))
            stack.enter_context(patch.object(codex_retry_service.account_task_store, "append_event"))
            stack.enter_context(patch.object(task_run_log, "TaskRunLogHandler", return_value=logging.NullHandler()))
            stack.enter_context(patch("config.reload_all"))
            acquire = stack.enter_context(patch("core.proxy.account_routes.acquire_account_proxy", side_effect=routes))
            stack.enter_context(patch.object(codex_retry_service, "check_stop_requested"))
            stack.enter_context(patch.object(codex_retry_service, "_build_roxy_account_setup", side_effect=self._successful_password_action))
            stack.enter_context(patch.object(codex_retry_service.time, "sleep"))
            stack.enter_context(patch.object(codex_retry_service, "_RUNNING_THREADS", {}))
            stack.enter_context(patch.object(codex_retry_service, "_RESERVED_AT", {}))
            stack.enter_context(patch.object(codex_retry_service, "_STOP_REQUESTED", set()))
            stack.enter_context(patch.object(roxybrowser_client, "_PROFILE_RELAYS", {}))
            stack.enter_context(patch.object(roxybrowser_client._cfg, "ROXY_KEEP_BROWSER_OPEN", True))
            stack.enter_context(patch("core.codex.roxy.oauth.run_roxy_chatgpt_account_action", side_effect=browser))
            stack.enter_context(task_run_log.stage_context(
                "twofa", task_id=501, run_id=601, identifier_namespace="operation", inherit=False,
            ))
            stack.enter_context(protocol_traffic.correlation_context(
                inherit=False, proxy_lease_id="previous-registration-lease", registration_job_id=31,
            ))
            before = protocol_traffic.current_correlation()
            result = codex_retry_service.run_twofa_worker(
                "unit@example.test", task_id=81, target_log_path=Path(tempdir) / "twofa.log",
                clear_log=False, manage_task=False, steps={"password"}, password_driver_override="roxy",
                **({"proxy_country_override": country} if country is not None else {}),
            )
            self.assertEqual(protocol_traffic.current_correlation(), before)

        self.assertTrue(result["ok"], result.get("message"))
        self.assertEqual(result["step_results"]["password"]["remote_receipt_state"], "confirmed")
        self.assertEqual([value["proxy_lease_id"] for value in observed], ["account-lease-1", "account-lease-2"])
        self.assertTrue(all("registration_job_id" not in value for value in observed))
        self.assertEqual([value["lease_id"] for value in persisted], ["account-lease-1", "account-lease-2"])
        self.assertEqual([value["operation_task_id"] for value in persisted], [501, 501])
        self.assertEqual(acquire.call_count, 2)
        for call in acquire.call_args_list:
            if country is None:
                self.assertNotIn("region", call.kwargs)
            else:
                self.assertEqual(call.kwargs["region"], country)

    def test_explicit_retry_country_applies_to_plan_and_account_routes(self):
        route = SimpleNamespace(
            proxy_url="http://route.example:8080", provider="unit", mode="pool", region="JP",
            lease=SimpleNamespace(lease_id="jp-lease"), release=Mock(),
            public_dict=Mock(return_value={"proxy_mode": "pool", "network_route": "proxy"}),
        )
        with tempfile.TemporaryDirectory() as tempdir, ExitStack() as stack:
            stack.enter_context(patch("config.reload_all"))
            stack.enter_context(patch.object(codex_retry_service.db, "get_account_by_email", return_value={
                "id": 44, "registration_proxy_region": "IN",
            }))
            stack.enter_context(patch.object(codex_retry_service.account_task_store, "get_task", return_value={}))
            stack.enter_context(patch.object(codex_retry_service.account_task_store, "append_event"))
            stack.enter_context(patch.object(task_run_log, "TaskRunLogHandler", return_value=logging.NullHandler()))
            stack.enter_context(patch.object(codex_retry_service, "check_stop_requested"))
            stack.enter_context(patch.object(codex_retry_service, "_build_roxy_account_setup", side_effect=self._successful_password_action))
            stack.enter_context(patch.object(codex_retry_service, "_run_retry_plan_check", return_value={
                "ok": True, "status": "success",
            }))
            stack.enter_context(patch.object(codex_retry_service, "_RUNNING_THREADS", {}))
            stack.enter_context(patch.object(codex_retry_service, "_RESERVED_AT", {}))
            stack.enter_context(patch.object(codex_retry_service, "_STOP_REQUESTED", set()))
            acquire = stack.enter_context(patch("core.proxy.account_routes.acquire_account_proxy", return_value=route))
            stack.enter_context(patch("core.codex.roxy.oauth.run_roxy_chatgpt_account_action", side_effect=lambda *_args, **kwargs: kwargs["action"]()))
            result = codex_retry_service.run_twofa_worker(
                "unit@example.test", task_id=81, target_log_path=Path(tempdir) / "twofa.log",
                clear_log=False, manage_task=False, steps={"password", "plan_check"},
                password_driver_override="roxy", proxy_country_override="JP",
            )
        self.assertTrue(result["ok"], result.get("message"))
        self.assertEqual(result["step_results"]["password"]["remote_receipt_state"], "confirmed")
        self.assertTrue(result["step_results"]["plan_check"]["ok"])
        self.assertEqual([call.kwargs["purpose"] for call in acquire.call_args_list], ["plan-check", "password-setup"])
        self.assertEqual([call.kwargs["region"] for call in acquire.call_args_list], ["JP", "JP"])

    def test_twofa_worker_writes_internal_logs_in_native_and_legacy_contexts(self):
        for native in (True, False):
            with self.subTest(native=native), tempfile.TemporaryDirectory() as tempdir, ExitStack() as stack:
                path = Path(tempdir) / "twofa.jsonl"
                route = SimpleNamespace(
                    proxy_url="http://route.example:8080", provider="unit", mode="pool", region="JP",
                    lease=SimpleNamespace(lease_id="account-lease"), release=Mock(),
                    public_dict=Mock(return_value={"proxy_mode": "pool", "network_route": "proxy"}),
                )
                stack.enter_context(patch.object(task_run_log, "_LOG_ROOT", Path(tempdir)))
                stack.enter_context(patch.object(codex_retry_service.db, "get_account_by_email", return_value={"id": 44}))
                stack.enter_context(patch.object(codex_retry_service.account_task_store, "get_task", return_value={}))
                stack.enter_context(patch.object(codex_retry_service.account_task_store, "append_event"))
                stack.enter_context(patch("config.reload_all"))
                stack.enter_context(patch("core.proxy.account_routes.acquire_account_proxy", return_value=route))
                stack.enter_context(patch.object(codex_retry_service, "check_stop_requested"))
                stack.enter_context(patch.object(codex_retry_service, "_build_roxy_account_setup", side_effect=self._successful_password_action))
                stack.enter_context(patch.object(codex_retry_service, "_RUNNING_THREADS", {}))
                stack.enter_context(patch.object(codex_retry_service, "_RESERVED_AT", {}))
                stack.enter_context(patch.object(codex_retry_service, "_STOP_REQUESTED", set()))
                stack.enter_context(patch("core.codex.roxy.oauth.run_roxy_chatgpt_account_action", side_effect=lambda *_args, **_kwargs: (
                    codex_retry_service.logger.warning("账号配置内部日志回归"), _kwargs["action"]()
                )))
                context = {"task_id": 501, "run_id": 601, "identifier_namespace": "operation"} if native else {}
                stack.enter_context(task_run_log.stage_context("account_setup", inherit=False, **context))
                result = codex_retry_service.run_twofa_worker(
                    "unit@example.test", task_id=81, target_log_path=path, clear_log=False,
                    manage_task=False, steps={"password"}, password_driver_override="roxy",
                )
                rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

            self.assertTrue(result["ok"], result.get("message"))
            self.assertEqual(result["step_results"]["password"]["remote_receipt_state"], "confirmed")
            internal = [row for row in rows if row["message"] == "账号配置内部日志回归"]
            self.assertEqual(len(internal), 1)
            self.assertEqual(internal[0]["event_type"], "log.record")
            self.assertEqual(internal[0]["task_id"], 501 if native else 81)
            self.assertEqual(internal[0]["run_id"], 601 if native else None)


if __name__ == "__main__":
    unittest.main()
