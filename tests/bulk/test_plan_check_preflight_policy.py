"""Literal PostgreSQL contracts for the opt-in plan_check database policy.

Expected eligibility/receipts are hand-written domain facts, never generated
by the SQL policy or generic preflight implementation under test.
"""
from __future__ import annotations


from tests.support_pg import PostgresTestCase


from tests.bulk.plan_check_preflight_policy_priority_minimum_blocker_cases import PlanCheckPreflightPolicyTestsPart1
from tests.bulk.plan_check_preflight_policy_registration_state_type_cases import PlanCheckPreflightPolicyTestsPart2
from tests.bulk.plan_check_preflight_policy_registration_email_propagation_cases import PlanCheckPreflightPolicyTestsPart3

class PlanCheckPreflightPolicyTests(PlanCheckPreflightPolicyTestsPart1, PlanCheckPreflightPolicyTestsPart2, PlanCheckPreflightPolicyTestsPart3, PostgresTestCase):
    pass
