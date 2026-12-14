"""大目标集合仍是一条查询和固定数量绑定参数。"""
import unittest

from tests.storage_support.array_bindings import submission_bindings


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
