# -*- coding: utf-8 -*-
from contextlib import nullcontext
import subprocess
import types
import unittest
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import Mock, patch

from core.extract_link import service as extract_link_service
from core.operations.stages import flow_for
from webui import runtime
from tests.support_pg import PostgresTestCase
from webui.app import create_app


class ExtractLinkServiceTests(unittest.TestCase):
    def test_documented_link_types_are_accepted(self):
        for link_type in (
            "pix",
            "gopay",
            "upi",
            "ideal",
            "ideal_short",
            "kakao_pay",
            "momo",
            "gcash",
            "paypal",
            "ph_short",
        ):
            self.assertEqual(extract_link_service._link_type(link_type), link_type)

    def test_query_link_types_returns_remote_enabled_type_metadata(self):
        response = Mock(status_code=200)
        response.json.return_value = {
            "ok": True,
            "items": [
                {"type": "pix", "label": "PIX", "visible": True, "enabled": True},
                {"type": "ideal", "label": "iDEAL", "visible": True, "enabled": False},
            ],
        }
        session = Mock()
        session.get.return_value = response
        requests_module = types.SimpleNamespace(Session=Mock(return_value=session))

        with (
            patch.object(extract_link_service, "_api_base", return_value="https://ple.bzb.qzz.io"),
            patch.object(extract_link_service, "_int_setting", return_value=30),
            patch.object(extract_link_service, "curl_requests", requests_module),
        ):
            result = extract_link_service.query_link_types()

        self.assertEqual(result["ok"], True)
        self.assertEqual(result["items"][0]["type"], "pix")
        self.assertFalse(result["items"][1]["enabled"])
        session.get.assert_called_once_with("https://ple.bzb.qzz.io/api/link-types", timeout=30)

    def test_paypal_options_are_limited_to_documented_fields(self):
        self.assertEqual(
            extract_link_service._paypal_options({
                "paypal_region_selected": "2",
                "paypal_country": "US",
                "paypal_currency": "USD",
                "paypal_region": "US/USD",
                "token": "must-not-pass",
            }),
            {
                "paypal_region_selected": 2,
                "paypal_country": "US",
                "paypal_currency": "USD",
                "paypal_region": "US/USD",
            },
        )

    def test_failed_account_type_falls_back_to_next_enabled_remote_type(self):
        with patch.object(
            extract_link_service,
            "query_link_types",
            return_value={"items": [
                {"type": "pix", "enabled": True},
                {"type": "momo", "enabled": True},
            ]},
        ):
            selected, fallback_from = extract_link_service._select_account_link_type(
                account={"extract_link_failed_types": ["momo"]},
                requested="momo",
            )

        self.assertEqual(selected, "pix")
        self.assertEqual(fallback_from, "momo")

    def test_extract_preflight_uses_existing_token_when_live(self):
        with (
            patch("core.accounts.liveness.service.run_account_live_check_inline", return_value={
                "accepted": True,
                "result": {"ok": True, "status": "live"},
            }) as run_inline,
            patch.object(extract_link_service.db, "get_account", return_value={"id": 7, "access_token": "fresh-live-token"}),
        ):
            token = extract_link_service._ensure_extract_token(account_id=7, email="masked@example.com")

        self.assertEqual(token, "fresh-live-token")
        run_inline.assert_called_once_with(
            account_id=7,
            email="masked@example.com",
            trigger="extract_preflight",
            force_refresh=False,
            parent_step_id="access_token",
        )

    def test_extract_preflight_refreshes_only_after_expired_token(self):
        progress = Mock()
        inline_results = [
            {
                "accepted": True,
                "result": {
                    "ok": False,
                    "status": "failed",
                    "http_status": 401,
                    "token_expired": True,
                    "error": "AT已过期/失效，请手动查活刷新",
                },
            },
            {
                "accepted": True,
                "result": {"ok": True, "status": "live", "validation_method": "email_otp"},
            },
        ]
        with (
            patch("core.accounts.liveness.service.run_account_live_check_inline", side_effect=inline_results) as run_inline,
            patch.object(
                extract_link_service.db,
                "get_account",
                return_value={"id": 7, "access_token": "new-token"},
            ),
        ):
            token = extract_link_service._ensure_extract_token(
                account_id=7,
                email="masked@example.com",
                progress=progress,
            )

        self.assertEqual(token, "new-token")
        self.assertEqual(run_inline.call_count, 2)
        self.assertEqual(run_inline.call_args_list[0].kwargs["trigger"], "extract_preflight")
        self.assertEqual(run_inline.call_args_list[1].kwargs["trigger"], "token_refresh_extract_preflight")
        self.assertTrue(run_inline.call_args_list[1].kwargs["force_refresh"])
        self.assertTrue(any("刷新 AT" in call.args[0] for call in progress.call_args_list))

    def test_extract_preflight_does_not_refresh_network_failure(self):
        with (
            patch("core.accounts.liveness.service.run_account_live_check_inline", return_value={
                "accepted": True,
                "result": {"ok": False, "status": "failed", "http_status": 503, "error": "HTTP 503"},
            }) as run_inline,
            patch.object(extract_link_service.db, "get_account") as get_account,
        ):
            with self.assertRaisesRegex(RuntimeError, "未判定为 Token 失效"):
                extract_link_service._ensure_extract_token(account_id=7, email="masked@example.com")

        run_inline.assert_called_once()
        get_account.assert_not_called()

    def test_extract_preflight_reads_current_switches_when_not_explicitly_passed(self):
        values = {
            "EXTRACT_LINK_PREFLIGHT_ENABLED": False,
            "EXTRACT_LINK_PREFLIGHT_REFRESH_AT_ENABLED": False,
        }
        with (
            patch.object(extract_link_service, "_runtime_setting", side_effect=lambda name, default=None: values.get(name, default)),
            patch("core.accounts.liveness.service.run_account_live_check_inline", return_value={
                "accepted": True, "result": {"ok": True, "status": "live"},
            }) as run_inline,
            patch.object(extract_link_service.db, "get_account", return_value={"access_token": "current-database-token"}),
        ):
            self.assertEqual("current-database-token", extract_link_service._ensure_extract_token(
                account_id=7, email="fixture@example.test",
            ))
            run_inline.assert_not_called()
            values["EXTRACT_LINK_PREFLIGHT_ENABLED"] = True
            self.assertEqual("current-database-token", extract_link_service._ensure_extract_token(
                account_id=7, email="fixture@example.test",
            ))
            run_inline.assert_called_once()
            self.assertFalse(run_inline.call_args.kwargs["force_refresh"])

    def test_explicit_preflight_switches_override_current_configuration(self):
        with (
            patch.object(extract_link_service, "_runtime_setting", return_value=True),
            patch("core.accounts.liveness.service.run_account_live_check_inline") as run_inline,
            patch.object(extract_link_service.db, "get_account", return_value={"access_token": "latest-database-token"}),
        ):
            token = extract_link_service._ensure_extract_token(
                account_id=7, email="fixture@example.test", preflight_enabled=False, refresh_at_enabled=False,
            )
        self.assertEqual("latest-database-token", token)
        run_inline.assert_not_called()

    def test_disabled_preflight_without_database_token_never_calls_live_service(self):
        with (
            patch("core.accounts.liveness.service.run_account_live_check_inline") as run_inline,
            patch.object(extract_link_service.db, "get_account", return_value={"access_token": ""}),
        ):
            with self.assertRaisesRegex(RuntimeError, "AT|access_token"):
                extract_link_service._ensure_extract_token(
                    account_id=7, email="fixture@example.test", preflight_enabled=False, refresh_at_enabled=True,
                )
        run_inline.assert_not_called()

    def test_disabled_refresh_does_not_invoke_refresh_callbacks_for_invalid_token(self):
        refresh_start = Mock()
        refresh_success = Mock()
        with (
            patch("core.accounts.liveness.service.run_account_live_check_inline", return_value={
                "accepted": True,
                "result": {"ok": False, "status": "failed", "http_status": 401, "token_expired": True},
            }) as run_inline,
            patch.object(extract_link_service.db, "get_account") as get_account,
        ):
            with self.assertRaisesRegex(RuntimeError, "刷新.*关闭|关闭.*刷新"):
                extract_link_service._ensure_extract_token(
                    account_id=7, email="fixture@example.test", preflight_enabled=True, refresh_at_enabled=False,
                    on_refresh_start=refresh_start, on_refresh_success=refresh_success,
                )
        run_inline.assert_called_once()
        self.assertFalse(run_inline.call_args.kwargs["force_refresh"])
        get_account.assert_not_called()
        refresh_start.assert_not_called()
        refresh_success.assert_not_called()

    def test_extract_flow_has_task_center_stages(self):
        self.assertEqual(
            ["preflight", "access_token", "refresh_token", "extract_link", "complete"],
            [step["key"] for step in flow_for("extract_link")],
        )

    def test_run_extract_reports_remote_events_and_safe_result_summary(self):
        reporter = Mock()
        remote_result = {
            "long_url": "https://pay.example/should-stay-out-of-task-summary",
            "image_url_png": "https://pay.example/qr.png",
            "payment_method": "pix",
            "expires_at": "2026-09-14T12:00:00Z",
        }
        with (
            patch.object(extract_link_service, "TaskReporter", return_value=reporter),
            patch.object(extract_link_service.db, "mark_account_extract_running", return_value=True),
            patch.object(extract_link_service.db, "update_account_extract") as update_extract,
            patch.object(extract_link_service, "_ensure_extract_token", return_value="fresh-token"),
            patch.object(extract_link_service, "_create_extract_job", return_value={"job_id": "job-701", "cdk_remaining": 8}),
            patch.object(
                extract_link_service,
                "_iter_sse_events",
                return_value=iter([
                    ("log", {"message": "正在生成支付信息"}),
                    ("result", {"result": remote_result}),
                ]),
            ),
            patch.object(extract_link_service._QUEUE_SLOTS, "release") as release,
        ):
            result = extract_link_service._run_extract(
                account_id=7,
                email="masked@example.com",
                access_token="stale-token",
                link_type="pix",
                cdk="cdk",
                trigger="manual",
                task_id=701,
            )

        self.assertTrue(result["ok"])
        self.assertEqual(remote_result, result["result"])
        reporter.start.assert_called_once_with("开始执行提炼")
        reporter.note.assert_any_call("正在生成支付信息", stage="extract_link", event_type="extract.remote_log")
        finish_kwargs = reporter.finish.call_args.kwargs
        self.assertEqual("success", finish_kwargs["status"])
        self.assertTrue(finish_kwargs["result_summary"]["has_link"])
        self.assertTrue(finish_kwargs["result_summary"]["has_qr"])
        self.assertNotIn("long_url", finish_kwargs["result_summary"])
        self.assertNotIn("image_url_png", finish_kwargs["result_summary"])
        self.assertGreaterEqual(update_extract.call_count, 2)
        release.assert_called_once_with()

    def test_explicit_remote_unsupported_error_is_terminal_unsupported(self):
        reporter = Mock()
        error_message = "当前账号不支持 MoMo 支付方式"
        with (
            patch.object(extract_link_service, "TaskReporter", return_value=reporter),
            patch.object(extract_link_service.db, "mark_account_extract_running", return_value=True),
            patch.object(extract_link_service.db, "update_account_extract") as update_extract,
            patch.object(extract_link_service.db, "mark_extract_link_type_failed") as mark_type_failed,
            patch.object(extract_link_service, "_ensure_extract_token", return_value="fresh-token"),
            patch.object(extract_link_service, "_create_extract_job", return_value={"job_id": "job-unsupported"}),
            patch.object(
                extract_link_service,
                "_iter_sse_events",
                return_value=iter([("error", {"message": error_message})]),
            ),
            patch.object(extract_link_service._QUEUE_SLOTS, "release"),
        ):
            result = extract_link_service._run_extract(
                account_id=7,
                email="masked@example.com",
                access_token="fresh-token",
                link_type="momo",
                cdk="cdk",
                trigger="manual",
                task_id=701,
            )

        self.assertEqual("unsupported", result["status"])
        self.assertEqual(error_message, result["error"])
        self.assertEqual("unsupported", reporter.finish.call_args.kwargs["status"])
        self.assertEqual(error_message, reporter.finish.call_args.kwargs["error"])
        mark_type_failed.assert_called_once_with(7, "momo", error_message)
        self.assertTrue(any(call.args[1]["status"] == "unsupported" for call in update_extract.call_args_list))

    def test_create_local_validation_and_session_errors_do_not_record_remote_intent(self):
        for payment_options, session_error, api_base in (
            ({"paypal_region_selected": "invalid"}, None, "https://extract.example.test"),
            ({"paypal_region_selected": "1"}, RuntimeError("local session preparation failed"), "https://extract.example.test"),
            ({"paypal_region_selected": "1"}, None, "invalid-api-base"),
        ):
            with self.subTest(session_error=bool(session_error), api_base=api_base):
                context = Mock(run_id=801)
                with (
                    patch.object(extract_link_service.db, "mark_account_extract_running", return_value=True),
                    patch.object(extract_link_service.db, "update_account_extract"),
                    patch.object(extract_link_service, "_ensure_extract_token", return_value="test-token"),
                    patch.object(extract_link_service, "_api_base", return_value=api_base),
                    patch.object(extract_link_service, "_session", side_effect=session_error) as prepare_session,
                    patch.object(extract_link_service._QUEUE_SLOTS, "release"),
                ):
                    result = extract_link_service._run_extract(
                        account_id=7,
                        email="masked@example.test",
                        access_token="test-token",
                        link_type="paypal",
                        cdk="test-cdk",
                        trigger="manual",
                        payment_options=payment_options,
                        operation_context=context,
                    )
                self.assertEqual("failed", result["status"])
                context.remote_request_started.assert_not_called()
                context.remote_request_receipt.assert_not_called()
                self.assertEqual(bool(session_error), prepare_session.called)

    def test_create_http_rejection_is_failed_with_rejected_receipt(self):
        context = Mock(run_id=801)
        response = Mock(status_code=400, text="private response body")
        session = Mock()
        session.post.return_value = response
        with (
            patch.object(extract_link_service.db, "mark_account_extract_running", return_value=True),
            patch.object(extract_link_service.db, "update_account_extract"),
            patch.object(extract_link_service, "_ensure_extract_token", return_value="test-token"),
            patch.object(extract_link_service, "_api_base", return_value="https://extract.example.test"),
            patch.object(extract_link_service, "_session", return_value=session),
            patch.object(extract_link_service._QUEUE_SLOTS, "release"),
        ):
            result = extract_link_service._run_extract(
                account_id=7,
                email="masked@example.test",
                access_token="test-token",
                link_type="pix",
                cdk="test-cdk",
                trigger="manual",
                operation_context=context,
            )

        self.assertEqual("failed", result["status"])
        self.assertNotIn("private response body", str(result))
        response.json.assert_not_called()
        context.remote_request_started.assert_called_once()
        self.assertEqual("rejected", context.remote_request_receipt.call_args.kwargs["outcome"])
        self.assertEqual(400, context.remote_request_receipt.call_args.kwargs["detail"]["http_status"])
        self.assertEqual("rejected", context.finish.call_args.kwargs["result_summary"]["remote_result_state"])
        self.assertEqual("extract_create_rejected", context.finish.call_args.kwargs["result_summary"]["cause_code"])

    def test_create_stdlib_http_rejection_keeps_safe_status(self):
        started = Mock()
        rejection = HTTPError("https://extract.example.test/api/extract", 403, "private detail", {}, None)
        with (
            patch.object(extract_link_service, "_api_base", return_value="https://extract.example.test"),
            patch.object(extract_link_service, "curl_requests", None),
            patch.object(extract_link_service, "urlopen", side_effect=rejection),
        ):
            with self.assertRaises(extract_link_service.ExtractCreateRejected) as caught:
                extract_link_service._create_extract_job(
                    token="test-token",
                    link_type="pix",
                    cdk="test-cdk",
                    on_request_started=started,
                )
        started.assert_called_once_with()
        self.assertEqual(403, caught.exception.http_status)
        self.assertNotIn("private detail", str(caught.exception))

    def test_create_stdlib_invalid_json_records_observed_unknown_without_body(self):
        context = Mock(run_id=801)
        response = Mock(status=200)
        response.read.return_value = b"private non-json response"
        with (
            patch.object(extract_link_service.db, "mark_account_extract_running", return_value=True),
            patch.object(extract_link_service.db, "update_account_extract"),
            patch.object(extract_link_service, "_ensure_extract_token", return_value="test-token"),
            patch.object(extract_link_service, "_api_base", return_value="https://extract.example.test"),
            patch.object(extract_link_service, "curl_requests", None),
            patch.object(extract_link_service, "urlopen", return_value=nullcontext(response)),
            patch.object(extract_link_service._QUEUE_SLOTS, "release"),
        ):
            result = extract_link_service._run_extract(
                account_id=7,
                email="masked@example.test",
                access_token="test-token",
                link_type="pix",
                cdk="test-cdk",
                trigger="manual",
                operation_context=context,
            )

        self.assertEqual("request_unknown", result["status"])
        self.assertNotIn("private non-json response", str(result))
        self.assertEqual("unknown", context.remote_request_receipt.call_args.kwargs["outcome"])
        detail = context.remote_request_receipt.call_args.kwargs["detail"]
        self.assertTrue(detail["response_observed"])
        self.assertEqual("invalid_json", detail["failure_kind"])
        self.assertEqual(200, detail["http_status"])
        self.assertEqual(
            "extract_create_invalid_json",
            context.finish.call_args.kwargs["result_summary"]["cause_code"],
        )

    def test_create_timeout_and_missing_job_id_keep_unknown_fence(self):
        for response, failure, response_observed, cause_code in (
            (None, TimeoutError("read timed out"), False, "extract_create_transport_error"),
            (Mock(status_code=200), None, True, "extract_create_missing_job_id"),
            (Mock(status_code=429), None, True, "extract_create_http_unknown"),
        ):
            with self.subTest(response_observed=response_observed):
                context = Mock(run_id=801)
                session = Mock()
                if failure is not None:
                    session.post.side_effect = failure
                else:
                    if response.status_code == 200:
                        response.json.return_value = {}
                    session.post.return_value = response
                with (
                    patch.object(extract_link_service.db, "mark_account_extract_running", return_value=True),
                    patch.object(extract_link_service.db, "update_account_extract"),
                    patch.object(extract_link_service, "_ensure_extract_token", return_value="test-token"),
                    patch.object(extract_link_service, "_api_base", return_value="https://extract.example.test"),
                    patch.object(extract_link_service, "_session", return_value=session),
                    patch.object(extract_link_service._QUEUE_SLOTS, "release"),
                ):
                    result = extract_link_service._run_extract(
                        account_id=7,
                        email="masked@example.test",
                        access_token="test-token",
                        link_type="pix",
                        cdk="test-cdk",
                        trigger="manual",
                        operation_context=context,
                    )
                self.assertEqual("request_unknown", result["status"])
                context.remote_request_started.assert_called_once()
                self.assertEqual("unknown", context.remote_request_receipt.call_args.kwargs["outcome"])
                self.assertEqual(
                    response_observed,
                    context.remote_request_receipt.call_args.kwargs["detail"]["response_observed"],
                )
                self.assertEqual(cause_code, context.finish.call_args.kwargs["result_summary"]["cause_code"])

    def test_enqueue_creates_native_extract_run_without_legacy_executor(self):
        with (
            patch.object(extract_link_service, "_provider_mode_enabled", return_value=True),
            patch.object(extract_link_service.db, "get_account", return_value={"id": 7, "email": "masked@example.com"}),
            patch.object(extract_link_service, "_select_account_link_type", return_value=("pix", None)),
            patch.object(extract_link_service, "_cdk", return_value="cdk"),
            patch.object(extract_link_service.db, "claim_account_extract", return_value=True),
            patch.object(extract_link_service.db, "update_account_extract") as update,
            patch.object(
                extract_link_service,
                "_submit_native_extract",
                return_value={
                    "accepted": True,
                    "busy": False,
                    "reused": False,
                    "task_id": 701,
                    "run_id": 801,
                    "status": "queued",
                },
            ) as submit,
        ):
            result = extract_link_service.enqueue_account_extract(
                account_id=7,
                email="masked@example.com",
                access_token="token",
                trigger="manual",
                link_type="pix",
                cdk="cdk",
                batch_id="batch-1",
            )

        self.assertTrue(result["accepted"])
        self.assertEqual(701, result["task_id"])
        self.assertEqual(801, result["run_id"])
        self.assertEqual("queued", result["status"])
        submit.assert_called_once_with(
            account_id=7,
            email="masked@example.com",
            trigger="manual",
            link_type="pix",
            cdk="cdk",
            payment_options=None,
            batch_id="batch-1",
            idempotency_key=None,
        )
        update.assert_called_once_with(
            7,
            {
                "ok": False,
                "status": "queued",
                "link_type": "pix",
                "message": "已入队",
            },
        )
        self.assertNotIn("access_token", submit.call_args.kwargs)
        self.assertNotIn("cdk", result)

    def test_enqueue_rejects_when_global_or_legacy_extract_switch_is_off(self):
        with (
            patch.object(extract_link_service, "_provider_mode_enabled", return_value=False),
            patch.object(extract_link_service.db, "get_account", return_value={"id": 7, "email": "masked@example.com"}),
            patch.object(extract_link_service.db, "claim_account_extract") as claim,
            patch.object(extract_link_service, "_submit_native_extract") as submit,
        ):
            result = extract_link_service.enqueue_account_extract(
                account_id=7,
                email="masked@example.com",
                access_token="token",
            )

        self.assertFalse(result["accepted"])
        self.assertFalse(result["busy"])
        claim.assert_not_called()
        submit.assert_not_called()

    def test_queued_legacy_handler_respects_disabled_global_switch(self):
        context = Mock()
        context.run = {"data": {"link_type": "pix"}}
        context.account_id = 7
        with (
            patch.object(extract_link_service, "_provider_mode_enabled", return_value=False),
            patch.object(extract_link_service, "_run_extract") as run_extract,
        ):
            extract_link_service._handle_extract_operation(context)

        context.finish.assert_called_once_with(
            status="failed",
            message="提链平台或提取能力已关闭",
            error="提链功能未启用",
            diagnostic=unittest.mock.ANY,
        )
        self.assertEqual("extract_provider_disabled", context.finish.call_args.kwargs["diagnostic"]["primary"]["reason_code"])
        run_extract.assert_not_called()

    def test_failed_extract_task_retry_uses_recorded_type_for_fallback(self):
        context = runtime.WebUIContext(Mock(), Mock())
        task = {
            "id": 701,
            "status": "failed",
            "task_type": "extract_link",
            "account_id": 7,
            "result_summary": {"link_type": "momo"},
        }
        account = {"id": 7, "email": "masked@example.com", "access_token": "fresh-token"}
        with (
            patch.object(runtime.account_task_store, "get_task", return_value=task),
            patch.object(runtime.db, "get_account", return_value=account),
            patch.object(runtime.extract_link_service, "enqueue_account_extract", return_value={
                "accepted": True,
                "busy": False,
                "task_id": 702,
                "status": "queued",
                "link_type": "pix",
                "fallback_from": "momo",
            }) as enqueue,
        ):
            result, status = context.retry_account_task_result(701)

        self.assertEqual(202, status)
        self.assertTrue(result["ok"])
        self.assertEqual("momo", enqueue.call_args.kwargs["link_type"])
        self.assertEqual("manual_retry", enqueue.call_args.kwargs["trigger"])


class ExtractLinkTypesEndpointTests(PostgresTestCase):
    def test_types_endpoint_proxies_without_requiring_cdk(self):
        client = create_app(auth_code="test-auth").test_client()
        with patch.object(
            extract_link_service,
            "query_link_types",
            return_value={
                "ok": True,
                "items": [{"type": "pix", "label": "PIX", "enabled": True}],
            },
        ):
            response = client.get("/api/extract-link/types", headers={"X-Auth-Code": "test-auth"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["items"][0]["type"], "pix")

    def test_bulk_extract_creates_batch_and_attaches_each_task(self):
        from core.storage import records
        from core.storage.operations import store

        ids = self.seed(records.ACCOUNTS, [{
            "email": f"masked-{value}@example.test", "current_plan_type": "free",
            "plus_promo_kind": "free_trial", "access_token": "synthetic-token",
        } for value in (7, 8)])
        with (
            patch("webui.routes.accounts._feature_unavailable", return_value=None),
            patch.object(extract_link_service, "_provider_mode_enabled", return_value=True),
            patch.object(extract_link_service, "_cdk", return_value="synthetic-cdk"),
            patch("core.operations.task_gateway.notify_dispatch"),
            patch.object(extract_link_service, "enqueue_account_extract", side_effect=AssertionError("单条提交")),
        ):
            client = create_app(auth_code="test-auth").test_client()
            response = client.post(
                "/api/accounts/extract-link-bulk",
                json={"account_ids": ids, "link_type": "pix"},
                headers={"X-Auth-Code": "test-auth"},
            )

        self.assertEqual(202, response.status_code)
        payload = response.get_json()
        self.assertEqual(2, payload["started_count"])
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT id,batch_id,account_id FROM {store._table('operation_tasks')} ORDER BY account_id")
            tasks = [dict(row) for row in cur.fetchall()]
        self.assertEqual([int(item["task_id"]) for item in payload["started"]], [row["id"] for row in tasks])
        self.assertEqual([int(payload["batch_id"])] * 2, [row["batch_id"] for row in tasks])

    def test_half_price_promotion_is_rejected_before_cdk_enqueue(self):
        account = {
            "id": 7,
            "email": "masked-7@example.com",
            "current_plan_type": "free",
            "plus_promo_kind": "discount",
            "plus_promo_discount_percentage": 50,
            "plus_trial_eligible": False,
            "access_token": "token-7",
        }
        with (
            patch("webui.routes.accounts._feature_unavailable", return_value=None),
            patch.object(extract_link_service.db, "get_account", return_value=account),
            patch.object(extract_link_service, "enqueue_account_extract") as enqueue,
        ):
            client = create_app(auth_code="test-auth").test_client()
            response = client.post(
                "/api/accounts/extract-link",
                json={"account_id": 7},
                headers={"X-Auth-Code": "test-auth"},
            )

        self.assertEqual(400, response.status_code)
        self.assertIn("半价", response.get_json()["error"])
        enqueue.assert_not_called()


class ExtractLinkConfigUiTests(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[2]

    def test_config_uses_remote_type_select(self):
        result = subprocess.run(
            ["node", "tests/config/vue_migration_contracts.cjs", "extract_remote_types"],
            cwd=self.ROOT, capture_output=True, text=True, check=False, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
