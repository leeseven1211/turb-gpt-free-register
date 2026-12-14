"""历史表达式适配的离线边界回归。"""
import unittest

from tests.storage_support import orm_record_fragment_checks as checks


class RecordFragmentTests(unittest.TestCase):
    def test_common_single_field_conditions_and_default_order_are_mapped(self):
        checks.check_common_single_field_conditions_and_default_order_are_mapped(self)

    def test_mapped_callbacks_keep_operators_and_do_not_accept_position_parameters(self):
        checks.check_mapped_callbacks_keep_operators_and_do_not_accept_position_parameters(self)

    def test_historical_readonly_subqueries_and_json_fragments_keep_bindings(self):
        checks.check_historical_readonly_subqueries_and_json_fragments_keep_bindings(self)

    def test_complete_statements_and_write_subqueries_are_rejected(self):
        checks.check_complete_statements_and_write_subqueries_are_rejected(self)

    def test_null_safe_comparison_operators_keep_bindings(self):
        checks.check_null_safe_comparison_operators_keep_bindings(self)

    def test_parameter_arity_is_still_checked_before_execution(self):
        checks.check_parameter_arity_is_still_checked_before_execution(self)
