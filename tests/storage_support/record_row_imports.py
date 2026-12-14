"""全新解释器中的行表首导入检查，不允许建立数据库连接。"""
import importlib
from unittest.mock import patch


def verify_first_import(module_name):
    with patch('psycopg.connect', side_effect=AssertionError('首导入禁止连接数据库')), \
            patch('psycopg.Connection.connect', side_effect=AssertionError('首导入禁止连接数据库')):
        imported = importlib.import_module(module_name)
        records = importlib.import_module('core.storage.records')
        names = ('claim_next_row',) if module_name.endswith('locked_claims') else (
            'patch_rows_where', 'patch_rows_where_returning', 'delete_rows_where_returning')
        for name in names:
            assert getattr(imported, name) is getattr(records, name), name
