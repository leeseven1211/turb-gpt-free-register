"""公开就绪探针：仅查询常量，不建表或返回连接信息。"""
from core.storage import postgres as postgres_store


def probe() -> dict:
    """保留未配置、异常和无效返回的历史分类。"""
    try:
        if not postgres_store.database_url():
            return {'ok': False, 'status': 'unconfigured', 'error': 'database_url_missing'}
        with postgres_store.connect() as connection, connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            row = cursor.fetchone()
        if row != (1,):
            return {'ok': False, 'status': 'failed', 'error': 'database_probe_invalid'}
        return {'ok': True, 'status': 'ok'}
    except Exception as exc:
        return {'ok': False, 'status': 'failed', 'error': type(exc).__name__}
