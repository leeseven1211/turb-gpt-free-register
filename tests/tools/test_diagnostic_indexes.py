"""同名索引必须逐键匹配诊断表达式，不能只检查 SQL 子串。"""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import Mock

from tools.migrations.migrate_operation_diagnostic_indexes import INDEX_PATHS, inspect_indexes


class DiagnosticIndexDefinitionTests(TestCase):
    def rows(self):
        return [dict(name=name, valid=True, index_ready=True, target_matches=True,
                     definition=f"CREATE INDEX {name} ON test.operation_runs USING btree "
                                f"((diagnostic #>> '{{{path}}}'::text[]), task_id, run_no DESC, id DESC) WHERE diagnostic IS NOT NULL",
                     predicate='(diagnostic IS NOT NULL)', method='btree', key_count=4, attribute_count=4,
                     unique=False, exclusion=False,
                     keys=[f"(diagnostic #>> '{{{path}}}'::text[])", 'task_id', 'run_no', 'id'],
                     options=[0, 0, 3, 3]) for name, path in INDEX_PATHS.items()]

    def inspect(self, rows):
        cur = Mock()
        cur.fetchall.return_value = rows
        return inspect_indexes(cur)

    def test_exact_definition_is_ready(self):
        self.assertTrue(self.inspect(self.rows())['ready'])

    def test_wrong_expression_keys_or_lifecycle_are_not_ready(self):
        for change in ('wrong_column', 'wrapped', 'extra_key', 'included_key', 'ascending', 'nulls_last',
                       'unique', 'wrong_target', 'invalid', 'not_ready'):
            with self.subTest(change=change):
                rows = deepcopy(self.rows())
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
                self.assertFalse(self.inspect(rows)['ready'])
