"""同名索引必须逐键匹配诊断表达式，不能只检查 SQL 子串。"""
from copy import deepcopy
from unittest import TestCase

from tests.storage_support.operations_diagnostic_pages import diagnostic_index_rows, inspect_diagnostic_index_rows


class DiagnosticIndexDefinitionTests(TestCase):
    def test_exact_definition_is_ready(self):
        self.assertTrue(inspect_diagnostic_index_rows(diagnostic_index_rows())['ready'])

    def test_wrong_expression_keys_or_lifecycle_are_not_ready(self):
        for change in ('wrong_column', 'wrapped', 'extra_key', 'included_key', 'ascending', 'nulls_last',
                       'unique', 'wrong_target', 'invalid', 'not_ready'):
            with self.subTest(change=change):
                rows = deepcopy(diagnostic_index_rows())
                row = rows[0]
                if change == 'wrong_column':
                    row['keys'][0] = row['keys'][0].replace('diagnostic', 'result_summary')
                    row['definition'] = row['definition'].replace('(diagnostic #>>', '(result_summary #>>')
                elif change == 'wrapped':
                    row['keys'][0] = 'lower(' + row['keys'][0] + ')'
                elif change == 'extra_key':
                    row['keys'].append('status')
                    row['key_count'] = row['attribute_count'] = 5
                elif change == 'included_key':
                    row['attribute_count'] = 5
                elif change in {'ascending', 'nulls_last'}:
                    row['options'][2] = 0 if change == 'ascending' else 1
                elif change == 'unique':
                    row['unique'] = True
                else:
                    row[{'wrong_target': 'target_matches', 'invalid': 'valid', 'not_ready': 'index_ready'}[change]] = False
                self.assertFalse(inspect_diagnostic_index_rows(rows)['ready'])
