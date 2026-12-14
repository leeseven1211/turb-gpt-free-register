"""同步领域能力在作用域退出后失效，业务模块不重新持有 SQL 或通用行表入口。"""
import ast
from pathlib import Path
import unittest

from core.storage.sub2api_import import AccountImportWork
from core.storage.sub2api_work import Sub2ApiWork
from core.storage.c2a_work import RepairSubmissionWork


class SyncStorageBoundaryTests(unittest.TestCase):
    def test_units_do_not_expose_raw_handle_or_universal_forwarder(self):
        for work in (Sub2ApiWork(object()), AccountImportWork(object(), "synthetic@example.test"),
                     RepairSubmissionWork(object())):
            for name in ("execute", "cursor", "commit", "rollback", "transaction", "connection", "conn", "call"):
                self.assertFalse(hasattr(work, name), (type(work).__name__, name))
            work._close()
            with self.assertRaisesRegex(RuntimeError, "已离开事务范围"):
                work._connection()

    def test_business_modules_have_no_raw_database_or_row_table_import(self):
        root = Path(__file__).resolve().parents[2]
        for directory in (root / "core/sales", root / "core/integrations"):
            for path in directory.rglob("*.py"):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom):
                        self.assertFalse(str(node.module or "").startswith("psycopg"), str(path))
                        if node.module == "core.storage":
                            self.assertNotIn("records", {item.name for item in node.names}, str(path))
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                        self.assertNotIn(node.func.attr, {"cursor", "execute", "executemany", "fetchone", "fetchall"}, str(path))
