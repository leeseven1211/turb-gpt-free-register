"""Team 对存储异常的稳定分类，驱动类型只在数据层识别。"""
import psycopg
from psycopg.errors import UniqueViolation


def is_store_error(error):
    return isinstance(error, psycopg.Error)


def is_active_account_conflict(error):
    return (isinstance(error, UniqueViolation)
            and error.diag.constraint_name == 'uq_operation_runs_active_account_family')


def execution_error_code(error):
    from core.storage.runtime_config import RuntimeConfigStoreError
    if isinstance(error, RuntimeConfigStoreError):
        return 'team_save_failed'
    if is_store_error(error):
        return 'team_store_unavailable'
    return None
