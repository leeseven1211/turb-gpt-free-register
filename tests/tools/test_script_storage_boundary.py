"""运维工具必须经专用数据层执行 SQL，命令入口不持有数据库会话。"""
import ast
import os
import subprocess
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class ScriptStorageBoundaryTests(unittest.TestCase):
    def test_database_statements_belong_to_storage(self):
        for directory in ('migrations', 'maintenance', 'benchmarks'):
            for path in sorted((ROOT / 'tools' / directory).glob('*.py')):
                with self.subTest(path=path.name):
                    tree = ast.parse(path.read_text(encoding='utf-8'))
                    violations = []
                    for node in ast.walk(tree):
                        if not isinstance(node, ast.Call):
                            continue
                        function = node.func
                        if isinstance(function, ast.Attribute) and function.attr in {
                            'execute', 'executemany', 'cursor', 'connect', 'connect_dedicated', '_connect',
                            'transaction', 'list_rows', 'insert_row', 'insert_row_if_absent', 'update_row',
                            'delete_row', 'advisory_xact_lock', 'sync_identity',
                        }:
                            # 销售跨远端行锁事务由主控明确留给后续销售批次；仅放行该调用。
                            if path.name == 'reconcile_sales_inventory.py' and function.attr == 'transaction':
                                continue
                            violations.append(node.lineno)
                    self.assertEqual(violations, [], f'{path.relative_to(ROOT)} 数据库操作行: {violations}')


    def test_direct_cli_help_keeps_repo_bootstrap_before_data_imports(self):
        environment = dict(os.environ, PYTHON_DOTENV_DISABLED='1')
        for script in ('migrations/backfill_account_device_profiles.py',
                       'migrations/backfill_legacy_device_profiles.py',
                       'benchmarks/benchmark_account_promotions.py', 'benchmarks/test_performance.py'):
            with self.subTest(script=script):
                result = subprocess.run([sys.executable, '-B', str(ROOT/'tools'/script), '--help'],
                                        cwd='/tmp', env=environment, text=True, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
