"""直接导入拆分后的行表模块不依赖 records 已被预先加载。"""
import subprocess
import sys
import unittest


class RecordRowFirstImportTests(unittest.TestCase):
    def test_first_import_keeps_alias_identity_without_database(self):
        for name in ('bulk', 'locked_claims'):
            with self.subTest(module=name):
                source = (
                    'from tests.storage_support.record_row_imports import verify_first_import; '
                    f'verify_first_import("core.storage.record_rows.{name}")'
                )
                result = subprocess.run([sys.executable, '-B', '-c', source], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
