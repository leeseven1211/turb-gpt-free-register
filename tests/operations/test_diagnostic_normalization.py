from copy import deepcopy
from datetime import datetime, timezone
from unittest import TestCase

from core.operations.diagnostics import normalize_diagnostic


_CONTEXT = {
    "task_type": "twofa_setup", "task_id": "1", "run_id": "2", "run_uuid": "test-run",
    "execution_id": "test-exec", "status": "failed",
}


def _event(event_id, state, *, stage="network", **fields):
    return {
        "id": str(event_id), "event_uuid": f"test-event-{event_id}", "run_id": "2", "task_id": "1", "stage": stage,
        "event_type": f"stage.{state}", "detail": {"step_state": state, **fields},
    }


class DiagnosticNormalizationTest(TestCase):
    def test_success_event_cannot_prove_failure(self):
        result = normalize_diagnostic(
            context=_CONTEXT, observation=None,
            evidence=[{"id": "3", "run_id": "2", "execution_id": "test-exec",
                       "stage": "network", "event_type": "stage.success",
                       "detail": {"step_state": "success"}}],
            legacy={"error_message": "未记录具体原因", "progress_stage": "network"},
        )
        self.assertIsNone(result["primary"]["location"])
        self.assertEqual(result["last_observed_stage"], "network")
        self.assertEqual(result["primary"]["resolution"], "missing")
        self.assertEqual(result["last_success"]["evidence_ref"]["event_id"], "3")

    def test_plain_run_event_can_prove_its_own_explicit_failure_location(self):
        result = normalize_diagnostic(
            context=_CONTEXT, observation=None, evidence=[_event(3, "failed", stage="twofa")],
            legacy={"failure_stage": "network", "failure_evidence": "inferred"},
        )
        self.assertEqual(result["primary"]["location"]["stage"], "twofa")
        self.assertEqual(result["primary"]["location"]["step_id"], "set_twofa")
        self.assertEqual(result["primary"]["location"]["evidence_ref"]["event_id"], "3")
        self.assertEqual(result["primary"]["resolution"], "missing")

    def test_failure_recovered_by_later_success_in_same_attempt(self):
        result = normalize_diagnostic(
            context=_CONTEXT, observation=None, evidence=[
                _event(4, "success", operation="network_preflight", request_id="request-a"),
                _event(3, "failed", operation="network_preflight", request_id="request-a",
                       reason_code="network_preflight_transport_timeout"),
            ],
            legacy={"failure_stage": "network", "failure_evidence": "inferred"},
        )
        self.assertIsNone(result["primary"]["location"])
        self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")
        self.assertEqual(result["last_success"]["evidence_ref"]["event_id"], "4")
        self.assertEqual(result["last_success"]["evidence_ref"]["event_uuid"], "test-event-4")
        self.assertEqual(result["related_causes"][0]["relation"], "recovered")
        self.assertEqual(result["related_causes"][0]["reason_code"], "network_preflight_transport_timeout")

    def test_different_request_success_does_not_recover_failure(self):
        result = normalize_diagnostic(
            context=_CONTEXT, observation=None,
            evidence=[
                _event(3, "failed", operation="network_preflight", request_id="request-a",
                       reason_code="network_preflight_transport_timeout"),
                _event(4, "success", operation="network_preflight", request_id="request-b"),
            ],
            legacy={},
        )
        self.assertEqual(result["primary"]["location"]["request_id"], "request-a")
        self.assertEqual(result["related_causes"], [])

    def test_only_correlated_failed_request_can_refine_current_coarse_cause(self):
        context = {**_CONTEXT, "request_id": "request-a", "route_attempt_no": 2}
        observation = {"primary": {"reason_code": "mfa_verify_failed",
                                   "location": {"operation": "mfa_verify", "request_id": "request-a"}}}

        def request(event_id, **changes):
            return _event(event_id, "failed", stage="mfa_challenge", operation="mfa_verify",
                          **({"request_id": "request-a", "execution_id": "test-exec", "route_attempt_no": 2,
                              "http_status": 429} | changes))

        matching = request(10)
        other_run = {**request(11), "run_id": "99"}
        other_task = {**request(12), "task_id": "99"}
        unrelated = [
            other_run, other_task, request(13, execution_id="previous-execution"),
            request(14, request_id="request-b"), request(15, route_attempt_no=1),
            request(16, request_id=None), request(17, execution_id=None),
            request(18, route_attempt_no=None),
        ]
        result = normalize_diagnostic(context=context, observation=observation,
                                      evidence=[matching, *unrelated], legacy={})
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_http_rate_limited")
        self.assertEqual(result["primary"]["location"]["request_id"], "request-a")
        self.assertEqual(result["primary"]["evidence"]["refs"], [{
            "kind": "event", "event_id": "10", "event_uuid": "test-event-10", "task_id": "1",
            "run_id": "2", "run_uuid": "test-run", "execution_id": "test-exec", "request_id": "request-a",
        }])

        result = normalize_diagnostic(context=context, observation=observation, evidence=unrelated, legacy={})
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_failed")
        self.assertEqual(result["primary"]["evidence"]["refs"], [])

    def test_failed_event_from_another_action_does_not_refine_current_cause(self):
        observation = {"primary": {"reason_code": "mfa_verify_failed",
                                   "location": {"operation": "mfa_verify"}}}
        result = normalize_diagnostic(
            context=_CONTEXT, observation=observation,
            evidence=[_event(3, "failed", operation="network_preflight",
                             reason_code="network_preflight_transport_timeout")],
            legacy={},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_failed")
        self.assertEqual([issue["reason_code"] for issue in result["issues"]],
                         ["network_preflight_transport_timeout"])

    def test_foreign_event_cannot_be_reintroduced_as_an_archived_reference(self):
        ref = {"kind": "event", "event_id": "3", "run_id": "2"}
        result = normalize_diagnostic(
            context=_CONTEXT,
            observation={"primary": {"reason_code": "internal.storage", "evidence": {"refs": [ref]}}},
            evidence=[{**_event(3, "failed"), "run_id": "99"}],
            legacy={},
        )
        self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")

    def test_legacy_cause_linked_to_recovered_failure_is_not_current_failure(self):
        result = normalize_diagnostic(
            context=_CONTEXT, observation=None, evidence=[
                _event(3, "failed", operation="network_preflight", request_id="request-a",
                       reason_code="network_preflight_transport_timeout"),
                _event(4, "success", operation="network_preflight", request_id="request-a"),
            ],
            legacy={"result_summary": {"cause_code": "network_preflight_transport_timeout",
                                       "failure_event_id": "3", "failure_evidence": "inferred"}},
        )
        self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")
        self.assertEqual(result["related_causes"][0]["reason_code"], "network_preflight_transport_timeout")

    def test_unidentified_event_cannot_confirm_recovery(self):
        result = normalize_diagnostic(
            context=_CONTEXT, observation=None, evidence=[
                _event(3, "failed", operation="network_preflight", reason_code="network_preflight_transport_timeout"),
                _event(4, "success", operation="network_preflight"),
            ],
            legacy={},
        )
        self.assertEqual(result["primary"]["reason_code"], "network_preflight_transport_timeout")
        self.assertEqual(result["related_causes"], [])

    def test_child_failure_is_only_a_related_cause(self):
        result = normalize_diagnostic(
            context=_CONTEXT, observation=None, evidence=[
                _event(3, "failed", stage="set_twofa", child_task_id="99", child_run_id="100",
                       reason_code="internal.storage"),
            ],
            legacy={},
        )
        self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")
        self.assertIsNone(result["primary"]["location"])
        self.assertEqual(result["related_causes"][0]["relation"], "child")
        self.assertEqual(result["related_causes"][0]["task_id"], "99")

    def test_only_four_verified_primary_references_are_adopted(self):
        events = [_event(event_id, "failed", stage="twofa") for event_id in range(3, 9)]
        refs = [{"kind": "event", "event_id": str(event_id), "run_id": "2"} for event_id in range(3, 9)]
        result = normalize_diagnostic(
            context=_CONTEXT,
            observation={"primary": {
                "reason_code": "internal.storage",
                "location": {"stage": "twofa", "evidence_ref": refs[-1]},
                "evidence": {"refs": [*refs, refs[0]]},
            }},
            evidence=events, legacy={},
        )
        primary = result["primary"]
        self.assertEqual(primary["location"]["evidence_ref"]["event_uuid"], "test-event-8")
        self.assertEqual([ref["event_id"] for ref in primary["evidence"]["refs"]], ["8", "3", "4", "5"])

    def test_structured_generic_cause_can_use_legacy_request_with_same_identity(self):
        context = {**_CONTEXT, "request_id": "request-a"}
        observation = {"primary": {"reason_code": "mfa_verify_failed", "location": {
            "operation": "mfa_verify", "request_id": "request-a",
        }}}
        request = {"operation": "mfa_verify", "request_id": "request-a", "execution_id": "test-exec",
                   "failure_kind": "transport_error", "exception_type": "Timeout"}
        result = normalize_diagnostic(
            context=context, observation=observation, evidence=[],
            legacy={"result_summary": {"auth_diagnostics": request}},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_transport_timeout")
        self.assertEqual(result["primary"]["location"]["request_id"], "request-a")

        result = normalize_diagnostic(
            context=context, observation=observation, evidence=[],
            legacy={"result_summary": {"auth_diagnostics": {**request, "request_id": "request-b"}}},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_failed")

    def test_same_direct_reason_in_two_requests_does_not_invent_one_primary_request(self):
        events = [
            _event(3, "failed", stage="mfa_challenge", operation="mfa_verify", request_id="request-a",
                   reason_code="mfa_verify_transport_timeout"),
            _event(4, "failed", stage="mfa_challenge", operation="mfa_verify", request_id="request-b",
                   reason_code="mfa_verify_transport_timeout"),
        ]
        result = normalize_diagnostic(context=_CONTEXT, observation=None, evidence=events, legacy={})
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_transport_timeout")
        self.assertEqual(result["primary"]["location"]["operation"], "mfa_verify")
        self.assertIsNone(result["primary"]["location"]["request_id"])
        self.assertEqual({ref["request_id"] for ref in result["primary"]["evidence"]["refs"]},
                         {"request-a", "request-b"})

    def test_conflicting_direct_causes_retain_both_references(self):
        events = [
            _event(3, "failed", stage="mfa_challenge", operation="mfa_verify", request_id="request-a",
                   reason_code="mfa_verify_transport_timeout"),
            _event(4, "failed", stage="mfa_challenge", operation="mfa_verify", request_id="request-a",
                   reason_code="mfa_verify_http_rate_limited"),
        ]
        result = normalize_diagnostic(context=_CONTEXT, observation=None, evidence=events, legacy={})
        self.assertEqual(result["primary"]["reason_code"], "diagnostic_evidence_conflict")
        self.assertEqual(result["primary"]["resolution"], "conflict")
        self.assertEqual({ref["event_id"] for ref in result["primary"]["evidence"]["refs"]}, {"3", "4"})
        self.assertEqual({issue["reason_code"] for issue in result["issues"]},
                         {"mfa_verify_transport_timeout", "mfa_verify_http_rate_limited"})

    def test_recovered_event_cannot_support_an_observed_primary(self):
        ref = {"kind": "event", "event_id": "3", "run_id": "2"}
        observation = {"primary": {
            "reason_code": "mfa_verify_transport_timeout",
            "location": {"stage": "mfa_challenge", "operation": "mfa_verify", "evidence_ref": ref},
        }}
        events = [
            _event(3, "failed", stage="mfa_challenge", operation="mfa_verify", request_id="request-a",
                   reason_code="mfa_verify_transport_timeout"),
            _event(4, "success", stage="mfa_challenge", operation="mfa_verify", request_id="request-a"),
        ]
        result = normalize_diagnostic(context=_CONTEXT, observation=observation, evidence=events, legacy={})
        self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")
        self.assertEqual(result["related_causes"][0]["relation"], "recovered")

    def test_historical_or_already_recovered_event_is_only_related(self):
        for relation in ("historical", "recovered"):
            with self.subTest(relation=relation):
                result = normalize_diagnostic(
                    context=_CONTEXT, observation=None,
                    evidence=[_event(3, "failed", reason_code="internal.storage", relation=relation)],
                    legacy={},
                )
                self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")
                self.assertEqual(result["related_causes"][0]["relation"], relation)

    def test_observation_scope_execution_filters_events_when_context_omits_it(self):
        context = {**_CONTEXT, "execution_id": None}
        observation = {"scope": {"execution_id": "current-exec"}, "primary": {
            "reason_code": "mfa_verify_failed", "location": {"operation": "mfa_verify"},
        }}
        result = normalize_diagnostic(
            context=context, observation=observation,
            evidence=[_event(3, "failed", operation="mfa_verify", execution_id="other-exec",
                             reason_code="mfa_verify_transport_timeout")],
            legacy={},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_failed")
        self.assertEqual(result["issues"], [])

    def test_observed_primary_event_reference_can_establish_current_request(self):
        reference = {"kind": "event", "event_id": "3", "run_id": "2"}
        observation = {"primary": {
            "reason_code": "mfa_verify_failed", "evidence": {"refs": [reference]},
        }}
        current = _event(3, "failed", stage="mfa_challenge", operation="mfa_verify",
                         request_id="request-a", execution_id="test-exec", reason_code="mfa_verify_failed")
        other = _event(4, "failed", stage="mfa_challenge", operation="mfa_verify",
                       request_id="request-b", execution_id="test-exec", reason_code="mfa_verify_http_rate_limited")
        result = normalize_diagnostic(context=_CONTEXT, observation=observation, evidence=[current, other], legacy={})
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_failed")
        self.assertEqual({ref["event_id"] for ref in result["primary"]["evidence"]["refs"]}, {"3"})

    def test_archived_reference_without_request_identity_cannot_back_current_request(self):
        reference = {"kind": "event", "event_uuid": "archived", "run_id": "2"}
        observation = {"primary": {
            "reason_code": "mfa_verify_transport_timeout", "evidence": {"refs": [reference]},
        }}
        result = normalize_diagnostic(
            context={**_CONTEXT, "request_id": "request-a"}, observation=observation, evidence=[], legacy={},
        )
        self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")

    def test_referenced_event_must_support_declared_stage_and_action(self):
        ref = {"kind": "event", "event_id": "3", "run_id": "2"}
        event = _event(3, "failed", stage="network", operation="network_preflight",
                       reason_code="network_preflight_transport_timeout")
        for claim in ({"stage": "network", "operation": "mfa_verify"}, {"stage": "twofa"}):
            with self.subTest(claim=claim):
                observation = {"primary": {
                    "reason_code": "mfa_verify_transport_timeout",
                    "location": {**claim, "evidence_ref": ref},
                }}
                result = normalize_diagnostic(context=_CONTEXT, observation=observation, evidence=[event], legacy={})
                self.assertEqual(result["primary"]["reason_code"], "network_preflight_transport_timeout")
                self.assertEqual(result["primary"]["location"]["stage"], "network")
                self.assertEqual(result["issues"], [])

    def test_equal_precision_reasons_for_same_event_are_conflicting(self):
        ref = {"kind": "event", "event_id": "3", "run_id": "2"}
        observation = {"primary": {"reason_code": "internal.storage", "evidence": {"refs": [ref]}}}
        event = _event(3, "failed", stage="mfa_challenge", operation="mfa_verify",
                       reason_code="mfa_verify_transport_timeout")
        result = normalize_diagnostic(context=_CONTEXT, observation=observation, evidence=[event], legacy={})
        self.assertEqual(result["primary"]["reason_code"], "diagnostic_evidence_conflict")
        self.assertEqual({item["reason_code"] for item in result["issues"]},
                         {"internal.storage", "mfa_verify_transport_timeout"})
        self.assertEqual([item["event_id"] for item in result["primary"]["evidence"]["refs"]], ["3"])

    def test_legacy_request_can_refine_an_event_generic_code_for_same_attempt(self):
        generic = _event(3, "failed", stage="mfa_challenge", operation="mfa_verify", request_id="request-a",
                         execution_id="test-exec", reason_code="mfa_verify_failed")
        request = {"operation": "mfa_verify", "request_id": "request-a", "execution_id": "test-exec",
                   "http_status": 429}
        context = {**_CONTEXT, "request_id": "request-a"}
        result = normalize_diagnostic(
            context=context, observation=None, evidence=[generic],
            legacy={"result_summary": {"auth_diagnostics": request}},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_http_rate_limited")
        self.assertEqual(result["primary"]["location"]["request_id"], "request-a")
        self.assertIn("3", {ref.get("event_id") for ref in result["primary"]["evidence"]["refs"]})
        result = normalize_diagnostic(
            context=context, observation=None, evidence=[generic],
            legacy={"result_summary": {"auth_diagnostics": {**request, "request_id": "request-b"}}},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_failed")

    def test_unbound_other_legacy_generic_cannot_block_direct_request_refinement(self):
        direct = _event(3, "failed", stage="mfa_challenge", operation="mfa_verify",
                        request_id="request-a", execution_id="test-exec", reason_code="mfa_verify_failed")
        legacy = {"cause_code": "plan_http_error", "result_summary": {"auth_diagnostics": {
            "operation": "mfa_verify", "request_id": "request-a", "execution_id": "test-exec", "http_status": 429,
        }}}
        result = normalize_diagnostic(context=_CONTEXT, observation=None, evidence=[direct], legacy=legacy)
        primary = result["primary"]
        self.assertEqual(primary["reason_code"], "mfa_verify_http_rate_limited")
        self.assertEqual(primary["location"]["request_id"], "request-a")
        self.assertIn("3", {ref.get("event_id") for ref in primary["evidence"]["refs"]})

    def test_legacy_partial_request_identity_cannot_claim_incompatible_events(self):
        events = [
            _event(3, "failed", stage="mfa_challenge", operation="mfa_verify", request_id="request-a",
                   execution_id="test-exec", route_attempt_no=1, reason_code="mfa_verify_failed"),
            _event(4, "failed", stage="mfa_challenge", operation="mfa_verify", request_id="request-b",
                   execution_id="test-exec", route_attempt_no=1, reason_code="mfa_verify_failed"),
        ]
        summary = {"auth_diagnostics": {"operation": "mfa_verify", "route_attempt_no": 1, "http_status": 429}}
        result = normalize_diagnostic(
            context=_CONTEXT, observation=None, evidence=events, legacy={"result_summary": summary},
        )
        self.assertEqual(result["primary"]["reason_code"], "mfa_verify_failed")
        limit = next(item for item in result["issues"] if item["reason_code"] == "mfa_verify_http_rate_limited")
        self.assertIsNone(limit["location"]["request_id"])
        self.assertTrue(all(ref["kind"] == "run_result" for ref in limit["evidence"]["refs"]))

    def test_unregistered_event_error_code_preserves_the_raw_code_and_reference(self):
        event = {**_event(3, "failed"), "error_code": "unmapped_event_code"}
        result = normalize_diagnostic(context=_CONTEXT, observation=None, evidence=[event], legacy={})
        self.assertEqual(result["primary"]["reason_code"], "unmapped_event_code")
        self.assertEqual(result["primary"]["resolution"], "missing")
        self.assertEqual(result["primary"]["evidence"]["refs"][0]["event_id"], "3")

    def test_structured_cause_is_independent_of_inferred_legacy_stage_and_text(self):
        observation = {"primary": {"reason_code": "internal.storage", "location": {"stage": "writeback"}}}
        legacy = {"error_message": "OpenAI 请求返回 HTTP 429", "failure_stage": "network",
                  "failure_evidence": "inferred"}
        result = normalize_diagnostic(context=_CONTEXT, observation=observation, evidence=[], legacy=legacy)
        self.assertEqual(result["primary"]["reason_code"], "internal.storage")
        self.assertEqual(result["primary"]["location"]["stage"], "writeback")
        self.assertEqual(result["origin"], "structured")

    def test_noncurrent_structured_scope_or_reference_cannot_prove_primary(self):
        for extra in (
            {"scope": {"run_id": "99"}},
            {"scope": {"execution_id": "other-exec"}},
            {"primary": {"reason_code": "internal.storage", "evidence": {
                "refs": [{"kind": "run_result", "run_id": "99"}],
            }}},
        ):
            with self.subTest(extra=extra):
                result = normalize_diagnostic(
                    context=_CONTEXT, observation={"primary": {"reason_code": "internal.storage"}} | extra,
                    evidence=[], legacy={},
                )
                self.assertEqual(result["primary"]["reason_code"], "task_failure_diagnostics_missing")

    def test_action_axes_remain_independent_and_success_has_secondary_issue(self):
        context = {**_CONTEXT, "status": "success", "source_token": "current-source",
                   "completed_at": datetime(2026, 12, 2, tzinfo=timezone.utc)}
        observation = {
            "primary": {"reason_code": "internal.storage"},
            "actions": [
                {"operation": "mfa_activate", "submission": "not_submitted"},
                {"operation": "mfa_verify", "response": "received", "local_result": "saved"},
            ],
        }
        result = normalize_diagnostic(context=context, observation=observation, evidence=[], legacy={})
        self.assertIsNone(result["primary"])
        self.assertEqual([issue["reason_code"] for issue in result["issues"]], ["internal.storage"])
        self.assertEqual(result["actions"], [
            {"operation": "mfa_activate", "request_id": None, "evidence_ref": None,
             "submission": "not_submitted", "response": "unobserved", "business_result": "unconfirmed",
             "local_result": "unobserved"},
            {"operation": "mfa_verify", "request_id": None, "evidence_ref": None, "submission": "unobserved",
             "response": "received", "business_result": "unconfirmed", "local_result": "saved"},
        ])
        self.assertEqual(result["basis"], {
            "source_token": "current-source", "terminal_status": "success", "execution_id": "test-exec",
            "completed_at": "2026-12-02T00:00:00+00:00", "evidence_tokens": [],
        })

    def test_inputs_unchanged_and_output_owns_nested_facts(self):
        inputs = {
            "context": {**_CONTEXT, "evidence_tokens": ["source-1"]},
            "observation": {
                "actions": [{"operation": "mfa_activate", "submission": "not_submitted",
                             "evidence_ref": {"kind": "run_result", "run_id": 2}}],
                "related_causes": [{"relation": "historical", "reason_code": "twofa_prior_activation_unconfirmed",
                                    "resolution": "coarse", "run_id": 99}],
            },
            "evidence": [_event(3, "success")],
            "legacy": {"result_summary": {"failure_stage": "network"}},
        }
        original = deepcopy(inputs)
        result = normalize_diagnostic(**inputs)
        result["basis"]["evidence_tokens"].append("new")
        result["actions"][0]["evidence_ref"]["run_id"] = "9"
        self.assertEqual(inputs, original)
        self.assertEqual(result["related_causes"][0]["run_id"], "99")

    def test_unknown_structured_code_is_retained_as_diagnostic_gap(self):
        result = normalize_diagnostic(
            context=_CONTEXT, observation={"primary": {"reason_code": "synthetic.unmapped",
                                                       "category": "remote_service", "resolution": "identified"}},
            evidence=[], legacy={},
        )
        self.assertEqual(result["primary"]["reason_code"], "synthetic.unmapped")
        self.assertEqual(result["primary"]["category"], "diagnostics")
        self.assertEqual(result["primary"]["resolution"], "missing")
