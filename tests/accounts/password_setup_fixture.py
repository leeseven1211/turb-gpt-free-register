"""纯协议补密码的执行、准入和持久任务接入。"""

from contextlib import ExitStack
import json
import logging
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch

from core.codex import retry_service as worker


class PasswordSetupFixture:
    def run_setup(
        self,
        *,
        steps=None,
        password_ok=True,
        twofa_ok=True,
        force_reset=False,
        fallback=False,
        reset_enabled=False,
        plan_ok=True,
        password_status=None,
        stop_after_password=False,
        log_records=None,
        password_behavior=None,
        routes=None,
        proxy_country=None,
        route_behavior=None,
        route_requests=None,
        password_driver="protocol",
        plan_driver=None,
    ):
        actions = []
        account = {"id": 42, "email": "fixture@example.test", "access_token": "fixture-old-at"}
        fence = {"run_id": 51, "execution_id": "fixture-execution", "lease_token": "fixture-lease"}
        route = SimpleNamespace(
            proxy_url="http://fixture.proxy:8080",
            provider="fixture",
            mode="pool",
            region="JP",
            release=Mock(),
            lease=SimpleNamespace(lease_id="fixture-proxy-lease", exit_ip="192.0.2.1"),
            public_dict=lambda: {"network_route": "proxy", "proxy_mode": "pool"},
        )

        def password_setup(email, *, proxy, execution_fence, checkpoint=None, report=None,
                           proxy_supplier=None, on_network_failure=None, route_recover=None):
            actions.append(("password", email, proxy, execution_fence))
            if route_behavior is not None:
                return route_behavior(proxy_supplier, on_network_failure, route_recover)
            if password_behavior is not None:
                return password_behavior(proxy_supplier, on_network_failure)
            if log_records is not None:
                logging.getLogger("password-setup-fixture").warning("fixture wait notice")
            if password_ok:
                account.update(access_token="fixture-new-at", extra_json={"account_password": "fixture-password", "account_password_state": "confirmed"})
            return {
                "ok": password_ok,
                "status": password_status or ("success" if password_ok else "failed"),
                "message": "补密码完成" if password_ok else "密码明确被拒绝",
                "password_driver": "protocol",
                "browser_opened": False,
                "remote_receipt_state": "none"
                if password_status == "deactivated"
                else "confirmed"
                if password_ok
                else "rejected",
                "mutation_submitted": password_status != "deactivated",
                "stop_requested": stop_after_password,
            }

        service = ModuleType("core.accounts.password_setup.service")
        service.run_protocol_password_setup = password_setup

        def password_reset(
            email,
            *,
            proxy,
            execution_fence,
            checkpoint=None,
            report=None,
            proxy_supplier=None,
            refresh_before_reset=True,
            refresh_config_snapshot=None,
            replay_mode="auto",
            prime_login=False,
        ):
            actions.append(("password_reset", email, proxy, execution_fence, prime_login))
            if password_ok:
                account.update(
                    access_token="fixture-new-at",
                    extra_json={
                        "account_password": "fixture-password",
                        "account_password_state": "confirmed",
                    },
                )
            return {
                "ok": password_ok,
                "status": password_status or ("success" if password_ok else "failed"),
                "message": "改密完成" if password_ok else "改密失败",
                "password_driver": "protocol",
                "password_reset": "confirmed" if password_ok else "unconfirmed",
                "password_confirmed": password_ok,
                "browser_opened": False,
                "remote_receipt_state": "confirmed" if password_ok else "rejected",
                "mutation_submitted": True,
                "stop_requested": stop_after_password,
            }

        reset_service = ModuleType("core.accounts.password_setup.reset")
        reset_service.run_protocol_password_reset = password_reset

        def twofa_setup(_email, current, *_args, **_kwargs):
            actions.append(("twofa", current.get("access_token")))
            if not twofa_ok:
                raise RuntimeError("fixture twofa rejected")
            return {
                "ok": True,
                "status": "success",
                "message": "2FA 完成",
                "twofa_driver": "protocol",
                "browser_opened": False,
            }

        def browser_setup(*_args, **kwargs):
            self.assertEqual(force_reset, kwargs["allow_password_reset"])
            actions.append(("browser",))
            options = worker._build_roxy_account_setup.call_args.kwargs
            for step in ("password", "twofa"):
                if options.get(f"include_{step}"):
                    options["step_results"][step] = {
                        "ok": True, "status": "success", "message": "离线浏览器步骤已确认",
                        "remote_receipt_state": "confirmed",
                    }

        def plan_check(*_args, **_kwargs):
            actions.append(("plan",))
            return {"ok": plan_ok, "status": "success" if plan_ok else "failed", "message": "套餐查询结果"}

        def persist_deactivated(*_args, **_kwargs):
            account["account_status"] = "deactivated"
            return True

        with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
            stack.enter_context(
                patch.dict(
                    sys.modules,
                    {
                        service.__name__: service,
                        reset_service.__name__: reset_service,
                    },
                )
            )
            stack.enter_context(patch("config.reload_all"))
            stack.enter_context(patch("config.account.ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED", fallback))
            stack.enter_context(patch("config.account.ACCOUNT_PASSWORD_RESET_ENABLED", reset_enabled))
            stack.enter_context(
                patch.object(worker.db, "get_account_by_email", side_effect=lambda _email: dict(account))
            )
            stack.enter_context(patch.object(worker.db, "update_account_twofa_status"))
            stack.enter_context(patch.object(worker.account_task_store, "get_task", return_value={}))
            stack.enter_context(patch.object(worker.account_task_store, "append_event"))
            path = Path(directory) / "setup.log"
            if log_records is None:
                stack.enter_context(patch.object(worker.task_run_log, "TaskRunLogHandler", return_value=logging.NullHandler()))
            else:
                from core.operations.executor import operation_log_context
                stack.enter_context(patch.object(worker.task_run_log, "_LOG_ROOT", Path(directory)))
                stack.enter_context(operation_log_context(SimpleNamespace(
                    run={"log_file": str(path)}, task_id=81, run_id=51,
                )))
            stack.enter_context(patch.object(worker, "check_stop_requested"))
            stack.enter_context(patch.object(worker, "_run_protocol_direct_twofa", side_effect=twofa_setup))
            stack.enter_context(patch.object(worker, "_run_retry_plan_check", side_effect=plan_check))
            stack.enter_context(
                patch.object(worker, "_persist_account_deactivated_result", side_effect=persist_deactivated)
            )
            stack.enter_context(patch.object(worker, "_build_roxy_account_setup", return_value=Mock()))
            stack.enter_context(patch.object(worker, "_manual_password_recovery_owner", return_value={}))
            stack.enter_context(patch(
                "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
                return_value=False,
            ))
            stack.enter_context(
                patch(
                    "core.auth.browser.password_recovery.PasswordRecoverySession",
                    return_value=SimpleNamespace(
                        resume=Mock(),
                        checkpoint=SimpleNamespace(state="confirmed"),
                    ),
                )
            )
            acquire = stack.enter_context(patch("core.proxy.account_routes.acquire_account_proxy",
                                     **({"side_effect": routes} if routes is not None else {"return_value": route})))
            stack.enter_context(
                patch("core.codex.roxy.oauth.run_roxy_chatgpt_account_action", side_effect=browser_setup)
            )
            stack.enter_context(patch.object(worker, "_RUNNING_THREADS", {}))
            stack.enter_context(patch.object(worker, "_RESERVED_AT", {}))
            stack.enter_context(patch.object(worker, "_STOP_REQUESTED", set()))
            result = worker.run_twofa_worker(
                account["email"],
                task_id=81,
                manage_task=False,
                clear_log=False,
                target_log_path=path,
                steps=steps or {"password"},
                password_driver_override=password_driver,
                plan_driver_override=plan_driver,
                twofa_driver_override="protocol",
                execution_fence=fence,
                force_password_reset=force_reset,
                proxy_country_override=proxy_country,
            )
            if log_records is not None:
                log_records.extend(json.loads(line) for line in path.read_text().splitlines())
            if route_requests is not None:
                route_requests.extend(call.kwargs for call in acquire.call_args_list)
        return result, actions, account, fence
