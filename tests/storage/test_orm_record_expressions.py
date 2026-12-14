"""基础行表保留字典结果、一次集合操作与条件优先级。"""
from tests.storage_support.orm_record_expression_work import exercise_expression_inputs, historical_complex_matches
from tests.storage_support.orm_record_expression_work import historical_extra_column_and_empty_queries
from tests.support_pg import PostgresTestCase


class RecordExpressionTests(PostgresTestCase):
    def test_read_and_mutation_callbacks_use_the_same_mapped_entity(self):
        ids, rows, total, changed, claimed, returned, deleted = exercise_expression_inputs()
        self.assertEqual([row['id'] for row in rows], list(reversed(ids)))
        self.assertEqual((total, changed, claimed), (2, 2, True))
        self.assertEqual(returned, [{'id': ids[1]}])
        self.assertEqual({row['id']: row['note'] for row in deleted}, {ids[0]: 'claimed', ids[1]: 'returned'})

    def test_complex_json_exists_and_readonly_cte_filters_keep_historical_behavior(self):
        row_id, rows = historical_complex_matches()
        self.assertEqual([row['id'] for row in rows], [row_id])
        self.assertEqual(rows[0]['url'], 'scheme:literal')

    def test_historical_non_model_columns_and_empty_filters_keep_query_contract(self):
        ids, selected, ordered, counts, empty_rows, statements = historical_extra_column_and_empty_queries()
        self.assertEqual([row['id'] for row in selected], [ids[0]])
        self.assertEqual([row['id'] for row in ordered], list(reversed(ids)))
        self.assertEqual(counts, [2, 2, 2])
        for rows in empty_rows:
            self.assertEqual({row['id'] for row in rows}, set(ids))
            self.assertTrue(all('legacy_rank' not in row for row in rows))
        self.assertEqual(len(statements), 3)
        for statement in statements:
            self.assertNotIn('ORDER BY', statement)
            self.assertNotIn('WHERE', statement)
