import json
import unittest
from collections.abc import Mapping
from types import MappingProxyType
from unittest.mock import patch

from core.operations.diagnostics import (
    ActionFact,
    DiagnosticValidationError,
    TaskDiagnostic,
    serialize_observation,
    validate_observation,
)
from core.operations.diagnostics import contracts


class UnreadableObservation(Mapping):
    def __getitem__(self, key):
        raise RuntimeError("fixture-only")

    def __iter__(self):
        return iter(("source_token",))

    def __len__(self):
        return 1


def pending_activation_observation():
    ref = {"kind": "run_result", "run_id": "9007199254740993", "event_id": None}
    return {
        "origin": "structured",
        "scope": {"task_type": "twofa_setup", "run_id": "9007199254740993"},
        "primary": {
            "kind": "blocked",
            "category": "account_state",
            "reason_code": "twofa_prior_activation_unconfirmed",
            "resolution": "identified",
            "component": "openai_auth",
            "location": {"operation": "twofa_candidate_check", "evidence_ref": ref},
            "evidence": {"source": "structured", "refs": [ref]},
        },
        "last_observed_stage": "network",
        "actions": [{
            "operation": "mfa_activate",
            "request_id": None,
            "submission": "not_submitted",
            "response": "not_applicable",
            "business_result": "not_applicable",
            "local_result": "not_attempted",
            "evidence_ref": ref,
        }],
        "related_causes": [{
            "relation": "historical",
            "reason_code": "twofa_prior_activation_unconfirmed",
            "resolution": "coarse",
            "evidence_ref": ref,
        }],
    }


class DiagnosticContractTests(unittest.TestCase):
    def test_diagnostic_does_not_define_execution_policy(self):
        self.assertTrue({"retryability", "next_action", "can_retry"}.isdisjoint(TaskDiagnostic.__annotations__))

    def test_pending_activation_preserves_independent_facts_and_copies_references(self):
        source = pending_activation_observation()
        copied = validate_observation(MappingProxyType(source))
        self.assertEqual(copied, source)
        self.assertEqual(copied["actions"][0]["submission"], "not_submitted")
        self.assertEqual(copied["related_causes"][0]["relation"], "historical")
        self.assertIsNone(copied["actions"][0]["evidence_ref"]["event_id"])
        source["primary"]["evidence"]["refs"][0]["run_id"] = "55"
        self.assertEqual(copied["actions"][0]["evidence_ref"]["run_id"], "9007199254740993")
        self.assertEqual(json.loads(json.dumps(copied)), copied)

    def test_bigint_identity_is_stringified_only_at_identity_fields(self):
        copied = validate_observation({
            "scope": {"task_id": 9007199254740993},
            "last_success": {"route_attempt_no": 2, "evidence_ref": {"kind": "event", "event_id": 31}},
        })
        self.assertEqual(copied["scope"]["task_id"], "9007199254740993")
        self.assertEqual(copied["last_success"]["evidence_ref"]["event_id"], "31")
        self.assertEqual(copied["last_success"]["route_attempt_no"], 2)

    def test_event_reference_preserves_real_uuid_without_a_numeric_id(self):
        reference = {"kind": "event", "event_id": None, "event_uuid": "archived-event"}
        copied = validate_observation({"last_success": {"evidence_ref": reference}})
        self.assertEqual(copied["last_success"]["evidence_ref"], reference)

    def test_bigint_identity_uses_canonical_positive_decimal(self):
        maximum = 2**63 - 1
        self.assertEqual(validate_observation({"scope": {
            "task_id": maximum, "run_id": 0, "attempt_id": "0",
        }}), {"scope": {"task_id": str(maximum), "run_id": None, "attempt_id": None}})
        self.assertEqual(validate_observation({"scope": {"task_id": str(maximum)}}),
                         {"scope": {"task_id": str(maximum)}})
        for invalid in ("0001", "00", -1, maximum + 1, str(maximum + 1), False):
            with self.subTest(invalid=invalid), self.assertRaises(DiagnosticValidationError):
                validate_observation({"scope": {"task_id": invalid}})

    def test_unknown_fields_and_invalid_types_fail_closed(self):
        for invalid in (
            {"next_action": "retry"},
            {"scope": {"task_id": True}},
            {"scope": {"run_id": "not-a-bigint"}},
            {"primary": {"evidence": {"http_status": True}}},
            {"primary": {"evidence": {"auth_token": "fixture-only"}}},
            {"last_success": {"operation": "未登记的原始错误内容"}},
            {"last_success": {"operation": "unregistered_fixture_action"}},
            {"actions": [{"operation": "mfa_activate", "submission": "unknown"}]},
            {"related_causes": [{"relation": "parent"}]},
            {"last_success": {"evidence_ref": {"kind": "invented"}}},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(DiagnosticValidationError):
                validate_observation(invalid)

    def test_evidence_refs_and_action_facts_require_discriminators(self):
        for invalid, required in (
            ({"actions": [{"submission": "unobserved"}]}, "operation"),
            ({"last_success": {"evidence_ref": {"event_id": None}}}, "kind"),
        ):
            with self.subTest(required=required), self.assertRaisesRegex(DiagnosticValidationError, required):
                validate_observation(invalid)
        pending = {
            "actions": [{"operation": "mfa_activate", "evidence_ref": {"kind": "run_result"}}],
            "last_success": {"evidence_ref": None},
        }
        self.assertEqual(validate_observation(pending), pending)

    def test_action_fact_requires_explicit_states_but_partial_observation_accepts_omission(self):
        self.assertEqual(ActionFact.__required_keys__, {
            "operation", "request_id", "submission", "response", "business_result", "local_result", "evidence_ref",
        })
        partial = {"actions": [{"operation": "mfa_activate"}]}
        self.assertEqual(validate_observation(partial), partial)

    def test_aggregate_bounds_apply_to_groups_and_samples(self):
        group = {"reason_code": "internal.storage", "count": 1}
        with self.assertRaises(DiagnosticValidationError):
            validate_observation({"aggregate": {"reason_groups": [group] * 21}})
        with self.assertRaises(DiagnosticValidationError):
            validate_observation({"aggregate": {"reason_groups": [{
                **group, "samples": [{"kind": "run_result", "run_id": "12"}] * 6,
            }]}})

    def test_empty_observation_remains_absent(self):
        self.assertIsNone(validate_observation(None))
        self.assertIsNone(serialize_observation(None))

    def test_serialization_falls_back_to_deterministic_diagnostic_gap(self):
        cyclic = {}
        cyclic["last_success"] = cyclic
        invalid_values = (
            cyclic,
            {"primary": {"evidence": {"http_status": float("nan")}}},
            {"basis": {"completed_at": object()}},
            {"last_success": {"evidence_ref": {"kind": "run_result", "summary": "字" * 24000}}},
        )
        expected = {
            "kind": "diagnostic_gap",
            "category": "diagnostics",
            "reason_code": "task_failure_diagnostics_missing",
            "resolution": "missing",
            "component": "diagnostics",
            "location": None,
            "evidence": {"source": "structured", "refs": []},
        }
        for invalid in invalid_values:
            result = serialize_observation(invalid)
            self.assertEqual(result, {"primary": expected})
        safe = serialize_observation(pending_activation_observation())
        self.assertEqual(safe, pending_activation_observation())

    def test_nul_in_supported_string_fields_cannot_reach_jsonb(self):
        invalid = {"last_success": {"evidence_ref": {"kind": "run_result", "summary": "a\x00b"}}}
        with self.assertRaises(DiagnosticValidationError):
            validate_observation(invalid)
        self.assertEqual(serialize_observation(invalid), serialize_observation({"next_action": "retry"}))

    def test_mapping_read_failure_is_a_diagnostic_gap(self):
        unreadable = {"basis": UnreadableObservation()}
        with self.assertRaisesRegex(DiagnosticValidationError, "无法读取"):
            validate_observation(unreadable)
        self.assertEqual(serialize_observation(unreadable), serialize_observation({"next_action": "retry"}))

    def test_nesting_limit_is_checked_independently_of_field_whitelist(self):
        valid = {"last_success": {"evidence_ref": {"kind": "run_result"}}}
        with patch.object(contracts, "MAX_DIAGNOSTIC_DEPTH", 4):
            self.assertEqual(validate_observation(valid), valid)
        with patch.object(contracts, "MAX_DIAGNOSTIC_DEPTH", 3):
            with self.assertRaisesRegex(DiagnosticValidationError, "最大嵌套层数"):
                validate_observation(valid)

    def test_json_byte_limit_counts_multibyte_strings_and_collection_items(self):
        exact = {"basis": {"evidence_tokens": [""]}}
        overhead = len(json.dumps(exact, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        multibyte, tail = divmod(contracts.MAX_DIAGNOSTIC_BYTES - overhead, 3)
        exact["basis"]["evidence_tokens"][0] = "字" * multibyte + "x" * tail
        self.assertEqual(validate_observation(exact), exact)
        exact["basis"]["evidence_tokens"].append("")
        with self.assertRaisesRegex(DiagnosticValidationError, "超过 64 KiB"):
            validate_observation(exact)
        for too_large in ([""] * contracts.MAX_DIAGNOSTIC_BYTES, ["x" * (contracts.MAX_DIAGNOSTIC_BYTES + 1)]):
            with self.assertRaisesRegex(DiagnosticValidationError, "超过 64 KiB"):
                validate_observation({"basis": {"evidence_tokens": too_large}})

    def test_serialization_order_is_independent_of_input_insertion_order(self):
        first = serialize_observation({"last_observed_stage": "network", "issues": []})
        second = serialize_observation({"issues": [], "last_observed_stage": "network"})
        self.assertEqual(json.dumps(first), json.dumps(second))
