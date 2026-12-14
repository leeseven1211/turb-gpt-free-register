"""存储驱动错误的稳定分类；业务不导入驱动或解析 SQLSTATE。"""
import psycopg
from psycopg.errors import DeadlockDetected, LockNotAvailable, QueryCanceled, SerializationFailure
from psycopg_pool import PoolTimeout

RETRYABLE_ROLLBACKS = (DeadlockDetected, LockNotAvailable, SerializationFailure, QueryCanceled)


def retryable_mutation_error(error):
    return isinstance(error, (psycopg.OperationalError, psycopg.InterfaceError, PoolTimeout,
                             ConnectionError, TimeoutError)) or getattr(error, 'sqlstate', None) in {
        '40001', '40P01', '55P03', '57014'}


def classify_settlement_failure(error):
    state = getattr(error, 'sqlstate', None)
    if state == '42501':
        return 'settlement_storage_permission_denied', True
    if isinstance(state, str) and state.startswith('28'):
        return 'settlement_storage_authentication_failed', True
    if isinstance(state, str) and state:
        if state.startswith('08') or state in {
                '40001', '40P01', '55P03', '57014', '57P01', '57P02', '57P03'}:
            return 'settlement_storage_unavailable', False
        return 'settlement_storage_sqlstate_unknown', True
    return 'settlement_storage_unavailable', False


def has_sqlstate(error):
    return bool(getattr(error, 'sqlstate', None))


def duplicate_active_account_error(error):
    return 'uq_operation_runs_active_account_family' in str(error) or 'duplicate key' in str(error).lower()
