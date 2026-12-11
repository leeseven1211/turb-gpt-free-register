"""C2A 导入的固定错误码必须保留可操作的任务中心分类。"""
from __future__ import annotations

import unittest

from core.operations.errors import _C2A_ERROR_DETAILS, classify_task_error


PLATFORM_CAUSES = (
    ("identity_invalid", "identity", "authentication", "授权目标邮箱无效"),
    ("session_invalid", "credential", "authentication", "授权会话设备缺失"),
    ("timeout", "transport", "transport", "平台授权请求超时"),
    ("connection_failed", "transport", "transport", "平台授权连接失败"),
    ("request_failed", "transport", "transport", "平台授权请求失败"),
    ("response_invalid", "contract", "remote_service", "平台授权响应无效"),
    ("unauthorized", "auth", "authentication", "平台授权认证失效"),
    ("cloudflare_challenge", "http", "remote_service", "平台授权遇到挑战"),
    ("forbidden", "http", "remote_service", "平台授权请求被禁止"),
    ("rate_limited", "http", "remote_service", "平台授权受限流"),
    ("service_unavailable", "http", "remote_service", "平台授权服务不可用"),
    ("http_rejected", "http", "remote_service", "平台授权请求被拒"),
    ("redirect_rejected", "auth", "authentication", "平台授权跳转被拒"),
    ("state_mismatch", "auth", "authentication", "平台授权状态不符"),
    ("callback_invalid", "contract", "remote_service", "平台授权回调无效"),
    ("login_required", "auth", "authentication", "平台授权需要登录"),
    ("consent_required", "workflow", "workflow", "平台授权需要同意"),
    ("account_selection_required", "workflow", "workflow", "平台授权需要选账号"),
    ("interaction_required", "workflow", "workflow", "平台授权需要交互"),
    ("authorization_rejected", "remote_rejected", "authentication", "平台授权被明确拒绝"),
    ("credentials_invalid", "credential", "authentication", "平台授权凭据无效"),
    ("credentials_expired", "credential", "authentication", "平台授权凭据已过期"),
    ("access_token_missing", "credential", "authentication", "平台授权缺少AT"),
    ("refresh_token_missing", "credential", "authentication", "平台授权缺少RT"),
    ("client_mismatch", "identity", "authentication", "平台授权客户端不符"),
    ("identity_mismatch", "identity", "authentication", "平台授权身份不符"),
    ("nonce_mismatch", "identity", "authentication", "平台授权随机值不符"),
    ("redirect_limit", "contract", "workflow", "平台授权跳转超限"),
)


class C2AErrorClassificationTests(unittest.TestCase):
    def test_platform_failures_keep_specific_cause_label_and_allowed_operation(self):
        from core.operations.diagnostics import get_reason
        from core.operations.error_labels import short_error_label

        for suffix, category, diagnostic_category, label in PLATFORM_CAUSES:
            code = "c2a_platform_" + suffix
            with self.subTest(code=code):
                value = classify_task_error(
                    "Platform 授权未完成", task_type="c2a_session_reimport",
                    result_summary={"error_code": code, "stage": "c2a_platform_oauth"},
                    task_status="failed",
                )
                self.assertEqual("external.c2a." + category, value["code"])
                self.assertEqual(code, value["cause_code"])
                self.assertEqual("c2a_platform_oauth", value["stage"])
                self.assertEqual(label, short_error_label(value))
                reason = get_reason(code)
                self.assertEqual(diagnostic_category, reason.category)
                self.assertNotIn(reason.specificity, {"missing", "conflict"})
                self.assertEqual(("c2a_platform_oauth",), reason.allowed_operations)
                self.assertIs(reason, get_reason(value["display_code"]))
                self.assertNotIn("停用", value["summary"])

    def test_platform_error_inventory_covers_every_helper_code(self):
        from core.integrations.c2a.platform_oauth import ERROR_CODES

        self.assertEqual({"c2a_platform_" + case[0] for case in PLATFORM_CAUSES}, set(ERROR_CODES))
        self.assertLessEqual(set(ERROR_CODES), _C2A_ERROR_DETAILS.keys())

    def test_coordination_failures_have_specific_reason_and_stage(self):
        from core.operations.diagnostics import get_reason
        from core.operations.error_labels import short_error_label

        cases = (
            ("c2a_authenticate_failed", "auth", "c2a_authenticate", "登录会话复用失败", "c2a_authenticate"),
            ("c2a_platform_session_unavailable", "credential", "c2a_platform_oauth", "平台授权会话不可用", "c2a_platform_oauth"),
            ("c2a_credentials_unconfirmed", "confirmation", "c2a_update", "凭据读回未确认", "c2a_credentials_readback"),
        )
        for code, category, stage, label, operation in cases:
            with self.subTest(code=code):
                value = classify_task_error(
                    "C2A 导入未完成", task_type="c2a_session_reimport",
                    result_summary={"error_code": code, "stage": stage}, task_status="failed",
                )
                self.assertEqual("external.c2a." + category, value["code"])
                self.assertEqual(stage, value["stage"])
                self.assertEqual(label, short_error_label(value))
                self.assertNotEqual("missing", get_reason(code).specificity)
                self.assertEqual((operation,), get_reason(code).allowed_operations)

    def test_platform_stage_facts_project_before_remote_write(self):
        from core.operations.progress import build_progress_snapshot

        stages = ("preflight", "c2a_resolve", "c2a_authenticate", "c2a_platform_oauth", "c2a_safety", "c2a_update", "result")
        snapshot = build_progress_snapshot(1, 2, "c2a_session_reimport", {
            "id": 2, "status": "failed", "progress_stage": "c2a_platform_oauth",
            "result_summary": {"stage": "c2a_platform_oauth", "error_code": "c2a_platform_consent_required"},
        }, [
            {"id": 1, "stage": "c2a_authenticate", "event_type": "stage.success", "detail": {"step_state": "success"}},
            {"id": 2, "stage": "c2a_platform_oauth", "event_type": "stage.failed", "detail": {"step_state": "failed"}},
        ])
        self.assertEqual(list(stages), [step["id"] for step in snapshot["main_steps"]])
        by_id = {step["id"]: step for step in snapshot["main_steps"]}
        self.assertEqual("复用登录会话", by_id["c2a_authenticate"]["label"])
        self.assertEqual("获取 Platform 凭据", by_id["c2a_platform_oauth"]["label"])
        self.assertEqual("更新 C2A 凭据", by_id["c2a_update"]["label"])
        self.assertEqual("success", by_id["c2a_authenticate"]["state"])
        self.assertEqual("failed", by_id["c2a_platform_oauth"]["state"])
        self.assertEqual("not_executed", by_id["c2a_update"]["display_status"])

    def test_note_only_platform_failure_preserves_authentication_record_gap(self):
        from core.operations.progress import build_progress_snapshot

        snapshot = build_progress_snapshot(1, 2, "c2a_session_reimport", {
            "id": 2, "status": "failed", "started_at": "2026-12-07T01:00:00Z", "completed_at": "2026-12-07T01:00:03Z",
            "result_summary": {"stage": "c2a_platform_oauth", "error_code": "c2a_platform_consent_required"},
        }, [
            {"id": 1, "stage": "c2a_authenticate", "event_type": "note.info", "created_at": "2026-12-07T01:00:01Z", "message": "复用登录会话"},
            {"id": 2, "stage": "c2a_platform_oauth", "event_type": "note.info", "created_at": "2026-12-07T01:00:02Z", "message": "获取 Platform 凭据"},
        ])
        by_id = {step["id"]: step for step in snapshot["main_steps"]}
        authentication = by_id["c2a_authenticate"]
        self.assertEqual(("pending", "gaps", None),
                         (authentication["state"], authentication["record_status"], authentication["completed_at"]))
        self.assertEqual("c2a_platform_oauth", snapshot["failure"]["stage"])
        self.assertEqual("not_executed", by_id["c2a_update"]["display_status"])

    def test_bulk_refresh_rejections_have_specific_short_labels(self):
        from core.operations.error_labels import short_error_label

        for code, label in (
            ("selection_expired", "批量名单已过期"),
            ("config_revision_changed", "配置版本已变化"),
        ):
            with self.subTest(code=code):
                self.assertEqual(label, short_error_label({"cause_code": code}))

    def test_monitor_failures_keep_their_actual_cause_and_short_label(self):
        from core.operations.error_labels import short_error_label

        cases = (
            ("c2a_remote_account_disabled", "external.c2a.local_policy", "远端账号已禁用"),
            ("c2a_remote_account_identity_changed", "external.c2a.identity", "远端邮箱已变化"),
            ("c2a_remote_at_invalid", "external.c2a.credential", "远端凭据仍失效"),
            ("c2a_repair_request_invalid", "external.c2a.local_policy", "修复请求标识缺失"),
            ("c2a_scan_storage_unavailable", "external.c2a.local_execution", "巡检存储不可用"),
            ("c2a_refresh_result_missing", "external.c2a.contract", "刷新结果缺失"),
            ("c2a_refresh_attempts_exhausted", "external.c2a.local_policy", "刷新失败已达上限"),
            ("c2a_upload_request_unknown", "external.c2a.confirmation", "上传回执未确认"),
            ("c2a_remote_diagnostic_missing", "external.c2a.contract", "远端诊断缺失"),
        )
        for code, category, label in cases:
            with self.subTest(code=code):
                result = classify_task_error(
                    "巡检修复未完成",
                    task_type="c2a_scan",
                    result_summary={"error_code": code, "stage": "c2a_resolve"},
                    task_status="failed",
                )
                self.assertEqual(category, result["code"])
                self.assertEqual(code, result["cause_code"])
                self.assertEqual("c2a_resolve", result["stage"])
                self.assertEqual(label, short_error_label(result))

    def test_every_registered_code_has_specific_category_and_stage(self):
        for code, (category, display, _message) in _C2A_ERROR_DETAILS.items():
            with self.subTest(code=code):
                value = classify_task_error(
                    "诊断原文",
                    task_type="c2a_session_reimport",
                    stage="complete",
                    result_summary={"error_code": code, "stage": "c2a_update"},
                    task_status="failed",
                )
                self.assertEqual(f"external.c2a.{category}", value["code"])
                self.assertEqual(code, value["error_code"])
                self.assertEqual(display, value["display_code"])
                self.assertEqual("c2a_update", value["stage"])
                self.assertNotIn("UNK", value["display_code"])

    def test_timeout_with_unknown_receipt_stays_transport_and_keeps_unknown_fact(self):
        result = classify_task_error(
            "请求超时",
            task_type="c2a_session_reimport",
            result_summary={
                "error_code": "c2a_timeout",
                "stage": "c2a_update",
                "outcome": "request_unknown",
            },
            task_status="attention_required",
        )
        self.assertEqual("external.c2a.transport", result["code"])
        self.assertTrue(result["reconcile_required"])
        self.assertEqual("unknown", result["remote_state_impact"])
        self.assertNotIn("封号", result["summary"])
        self.assertNotIn("鉴权", result["summary"])

    def test_prewrite_timeout_does_not_claim_remote_update_is_pending(self):
        result = classify_task_error(
            "请求超时",
            task_type="c2a_session_reimport",
            result_summary={
                "error_code": "c2a_timeout",
                "stage": "c2a_safety",
                "remote_update_started": False,
            },
            task_status="failed",
        )
        self.assertEqual("external.c2a.transport", result["code"])
        self.assertEqual("c2a_safety", result["stage"])
        self.assertIn("未更新远端账号", result["summary"])
        self.assertNotIn("待确认", result["summary"])

    def test_client_update_stage_keeps_unknown_remote_result(self):
        result = classify_task_error(
            "请求超时", task_type="c2a_session_reimport",
            result_summary={
                "error_code": "c2a_timeout", "stage": "update_account",
                "remote_update_started": True, "outcome": "request_unknown",
            },
            task_status="attention_required",
        )
        self.assertEqual("C2A 更新请求超时，未收到更新回执", result["summary"])
        self.assertTrue(result["reconcile_required"])
        self.assertNotIn("未更新远端账号", result["summary"])

    def test_create_rejected_has_specific_remote_rejection_category(self):
        result = classify_task_error(
            "远端拒绝新建", task_type="c2a_session_reimport",
            result_summary={
                "error_code": "c2a_create_rejected", "stage": "create_account",
                "action": "create", "remote_update_started": True,
            },
            task_status="failed",
        )
        self.assertEqual("external.c2a.remote_rejected", result["code"])
        self.assertEqual("C2A-REMOTE-003", result["display_code"])
        self.assertEqual("create_account", result["stage"])
        self.assertIn("拒绝新建", result["summary"])

    def test_create_unconfirmed_keeps_confirmation_category_and_unknown_result(self):
        result = classify_task_error(
            "未返回有效创建回执", task_type="c2a_session_reimport",
            result_summary={
                "error_code": "c2a_create_unconfirmed", "stage": "c2a_update",
                "action": "create", "remote_update_started": True,
                "outcome": "request_unknown",
            },
            task_status="attention_required",
        )
        self.assertEqual("external.c2a.confirmation", result["code"])
        self.assertEqual("C2A-CONFIRM-002", result["display_code"])
        self.assertIn("创建回执", result["summary"])
        self.assertTrue(result["reconcile_required"])
        self.assertEqual("unknown", result["remote_state_impact"])

    def test_create_timeout_describes_missing_receipt_without_claiming_no_write(self):
        for stage, action in (("c2a_update", "create"), ("create_account", "")):
            with self.subTest(stage=stage, action=action):
                result = classify_task_error(
                    "请求超时", task_type="c2a_session_reimport",
                    result_summary={
                        "error_code": "c2a_timeout", "stage": stage,
                        "action": action, "remote_update_started": True,
                        "outcome": "request_unknown",
                    },
                    task_status="attention_required",
                )
                self.assertEqual("external.c2a.transport", result["code"])
                self.assertEqual("C2A 新建请求超时，未收到导入回执", result["summary"])
                self.assertTrue(result["reconcile_required"])
                self.assertNotIn("未更新远端账号", result["summary"])

    def test_receipt_writeback_failure_covers_both_import_actions(self):
        for action in ("create", "update"):
            with self.subTest(action=action):
                result = classify_task_error(
                    "本地写回失败", task_type="c2a_session_reimport",
                    result_summary={
                        "error_code": "c2a_local_receipt_writeback_failed",
                        "stage": "local_writeback", "action": action,
                    },
                    task_status="failed",
                )
                self.assertEqual("external.c2a.local_writeback", result["code"])
                self.assertEqual("C2A 导入已确认，但本地回执写回失败", result["summary"])

    def test_arbitrary_remote_text_does_not_create_a_specific_c2a_cause(self):
        result = classify_task_error(
            "remote claimed auth failure",
            task_type="c2a_session_reimport",
            error_code="future_unverified",
            task_status="failed",
        )
        self.assertNotEqual("external.c2a.auth", result["code"])


if __name__ == "__main__":
    unittest.main()
