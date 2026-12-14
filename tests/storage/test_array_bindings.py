"""大目标集合仍是一条查询和固定数量绑定参数。"""
import unittest

from tests.storage_support.array_bindings import expression_bindings, submission_bindings


class ArrayBindingTests(unittest.TestCase):
    def test_large_submission_collections_keep_constant_typed_bindings(self):
        small = submission_bindings(2)
        large = submission_bindings(65529)
        for name, result in large.items():
            with self.subTest(query=name):
                self.assertEqual(result['bindings'], small[name]['bindings'])
                self.assertLess(result['bindings'], 40)
                self.assertEqual(result['array_lengths'], [65529] * result['expected_arrays'])
                self.assertEqual(result['any_count'], result['expected_arrays'])

    def test_cross_domain_expression_shapes_keep_typed_single_arrays(self):
        small = expression_bindings(2)
        large = expression_bindings(65529)
        for index, (bindings, length, item_type) in enumerate(large):
            with self.subTest(expression=index):
                self.assertEqual(bindings, small[index][0])
                self.assertEqual(length, 65529)
                self.assertIn(item_type, ('BIGINT', 'TEXT'))
