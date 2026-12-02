from unittest import TestCase

from core.operations.diagnostics import diagnostic_error_info, normalize_diagnostic, project_diagnostic
from core.operations.errors import classify_task_error


def _normalize(task_type, **legacy):
    return normalize_diagnostic(
        context={"task_type": task_type, "task_id": 1, "run_id": 2, "status": "failed"},
        observation=None, evidence=[], legacy=legacy,
    )


class DiagnosticLegacyTest(TestCase):
    def test_explicit_storage_error_code_survives_old_text_or_empty_text(self):
        for message in ("OpenAI 请求返回 HTTP 429", ""):
            with self.subTest(message=message):
                result = _normalize("email_change", error_code="internal.storage", error_message=message)
                self.assertEqual(result["primary"]["reason_code"], "internal.storage")
                self.assertEqual(result["primary"]["component"], "postgres")
                self.assertEqual(result["origin"], "legacy_adapter")

    def test_structured_legacy_mfa_timeout_preserves_operation_across_task_types(self):
        diagnostics = {"operation": "mfa_verify", "failure_kind": "transport_error", "exception_type": "Timeout"}
        for task_type in ("token_refresh", "twofa_setup"):
            with self.subTest(task_type=task_type):
                result = _normalize(
                    task_type, error_message="TOTP MFA 未完成", progress_stage="network",
                    failure_stage="network", failure_evidence="inferred",
                    result_summary={"auth_diagnostics": diagnostics},
                )
                primary = result["primary"]
                self.assertEqual(primary["reason_code"], "mfa_verify_transport_timeout")
                self.assertEqual(primary["location"]["operation"], "mfa_verify")
                self.assertIsNone(primary["location"]["stage"])
                self.assertEqual(primary["evidence"]["exception_type"], "Timeout")
                self.assertEqual(result["last_observed_stage"], "network")

    def test_http_rate_limited_projects_catalog_short_phrase_and_legacy_display_code(self):
        result = _normalize(
            "token_refresh", error_code="mfa_verify_http_error",
            result_summary={"auth_diagnostics": {
                "operation": "mfa_verify", "failure_kind": "http_error", "http_status": 429,
            }},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_http_rate_limited")
        self.assertEqual(result["primary"]["evidence"]["http_status"], 429)
        labels = project_diagnostic(result, catalog_version=1)
        self.assertEqual(labels["reason_label"], "双重验证请求受限流")
        self.assertEqual(labels["category_label"], "远端服务")
        self.assertEqual(diagnostic_error_info(result, legacy_policy={})["cause_display_code"], "OA-MFA-429")
        self.assertNotIn("next_action", labels)

        plan = _normalize("plan_check", cause_display_code="OA-PLAN-429")
        self.assertEqual(project_diagnostic(plan, catalog_version=1)["reason_label"], "套餐请求受限流")

    def test_receipt_unknown_does_not_hide_known_request_failure(self):
        result = _normalize(
            "token_refresh", error_code="request_unknown",
            result_summary={
                "outcome": "request_unknown",
                "auth_diagnostics": {
                    "operation": "mfa_verify", "failure_kind": "transport_error", "exception_type": "Timeout",
                },
            },
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_transport_timeout")

    def test_error_info_copies_only_existing_legacy_policy(self):
        legacy_policy = classify_task_error(
            "远端结果待确认：查活失败", error_code="request_unknown",
            result_summary={"outcome": "request_unknown"},
        )
        result = _normalize("token_refresh", cause_code="internal.storage")
        info = diagnostic_error_info(result, legacy_policy=legacy_policy)
        self.assertEqual(info["cause_code"], "internal.storage")
        self.assertEqual(info["stage"], None)
        for key in ("retryability", "remote_state_impact", "next_action", "reconcile_required"):
            self.assertEqual(info[key], legacy_policy[key])
            self.assertNotIn(key, diagnostic_error_info(result, legacy_policy={}))
        self.assertNotEqual(info["summary"], legacy_policy["summary"])

    def test_unrelated_auth_records_are_not_combined_to_infer_a_timeout(self):
        result = _normalize(
            "token_refresh", result_summary={
                "auth_diagnostics": {"operation": "mfa_verify", "request_id": "request-a"},
                "cause_diagnostics": {"failure_kind": "transport_error", "exception_type": "Timeout",
                                      "request_id": "request-b"},
            },
        )
        self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")
        self.assertIsNone(result["primary"]["location"])

    def test_legacy_snapshot_scope_must_match_current_run(self):
        result = _normalize(
            "token_refresh", result_summary={"run_id": 99, "cause_code": "internal.storage"},
        )
        self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")

    def test_nested_legacy_request_disagrees_with_its_containing_snapshot(self):
        result = _normalize(
            "token_refresh", result_summary={"request_id": "request-a", "auth_diagnostics": {
                "operation": "mfa_verify", "request_id": "request-b", "http_status": 429,
            }},
        )
        self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")
        self.assertIsNone(result["primary"]["location"])

    def test_legacy_request_inherits_identity_from_its_containing_snapshot(self):
        result = _normalize(
            "token_refresh", result_summary={"request_id": "request-a", "auth_diagnostics": {
                "operation": "mfa_verify", "http_status": 429,
            }},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_http_rate_limited")
        self.assertEqual(result["primary"]["location"]["request_id"], "request-a")

    def test_same_precision_legacy_codes_preserve_conflict_and_deduplicate_aliases(self):
        conflicting = _normalize(
            "token_refresh", cause_code="internal.storage",
            result_summary={"cause_code": "mfa_verify_transport_timeout"},
        )
        self.assertEqual(conflicting["primary"]["reason_code"], "diagnostic_evidence_conflict")
        self.assertEqual({item["reason_code"] for item in conflicting["issues"]},
                         {"internal.storage", "mfa_verify_transport_timeout"})

        matching = _normalize("token_refresh", cause_code="mfa_verify_transport_timeout",
                              result_summary={"cause_code": "NET-MFA-001"})
        self.assertEqual(matching["primary"]["reason_code"], "mfa_verify_transport_timeout")
        self.assertEqual(matching["issues"], [])

    def test_raw_plan_check_429_uses_specific_reason_and_refines_generic_code(self):
        for code in ("", "plan_http_error"):
            with self.subTest(code=code):
                result = _normalize("plan_check", error_code=code, result_summary={
                    "request_diagnostics": {"operation": "plan_check", "http_status": 429},
                })
                self.assertEqual(result["primary"]["reason_code"], "plan_http_rate_limited")
                self.assertEqual(result["primary"]["location"]["operation"], "plan_check")
                self.assertEqual(project_diagnostic(result, catalog_version=1)["reason_label"], "套餐请求受限流")

    def test_nested_saved_cause_refines_outer_unknown_or_coarse_code(self):
        for outer in ("synthetic_unmapped", "mfa_verify_failed"):
            with self.subTest(outer=outer):
                result = _normalize(
                    "token_refresh", error_code=outer,
                    error_info={"cause_code": "internal.storage", "cause_display_code": "SYS-DB-001"},
                )
                self.assertEqual(result["primary"]["reason_code"], "internal.storage")
                self.assertEqual(result["primary"]["resolution"], "identified")
                self.assertEqual(sum(item["reason_code"] == "internal.storage" for item in result["issues"]), 0)

    def test_nested_saved_cause_can_supply_request_identity_missing_from_parent(self):
        context = {
            "task_type": "token_refresh", "task_id": "1", "run_id": "2",
            "execution_id": "current-exec", "request_id": "current-request", "status": "failed",
        }
        saved = {"execution_id": "current-exec", "request_id": "current-request", "cause_code": "internal.storage"}
        result = normalize_diagnostic(
            context=context, observation=None, evidence=[],
            legacy={"error_code": "mfa_verify_failed", "error_info": saved},
        )
        self.assertEqual(result["primary"]["reason_code"], "internal.storage")
        self.assertEqual(result["primary"]["evidence"]["refs"][0]["request_id"], "current-request")

        conflicting = normalize_diagnostic(
            context=context, observation=None, evidence=[],
            legacy={"request_id": "previous-request", "error_info": saved},
        )
        self.assertEqual(conflicting["primary"]["reason_code"], "task_failure_diagnostics_missing")

    def test_separate_legacy_request_cannot_displace_action_specific_generic_cause(self):
        result = _normalize(
            "token_refresh", cause_code="mfa_verify_failed",
            result_summary={"request_diagnostics": {"operation": "plan_check", "http_status": 429}},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_failed")
        self.assertEqual([item["reason_code"] for item in result["issues"]], ["plan_http_rate_limited"])

    def test_unknown_legacy_code_stays_available_for_migration(self):
        result = _normalize("email_change", error_code="synthetic_unmapped_legacy_code", error_message="")
        self.assertEqual(result["primary"]["reason_code"], "synthetic_unmapped_legacy_code")
        self.assertEqual(result["primary"]["resolution"], "missing")

    def test_clear_text_can_supplement_history_but_cannot_prove_location(self):
        result = _normalize("email_change", error_message="邮箱换绑失败: UndefinedColumn", progress_stage="network")
        self.assertEqual(result["primary"]["reason_code"], "internal.storage")
        self.assertEqual(result["primary"]["evidence"]["source"], "legacy_text")
        self.assertIsNone(result["primary"]["location"])
