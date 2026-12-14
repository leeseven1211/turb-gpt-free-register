"""邮箱领域可识别的存储故障类型，不要求业务依赖数据库驱动。"""
from psycopg import Error as DatabaseError
from psycopg_pool import PoolTimeout as PoolTimeout


def is_database_error(error: BaseException) -> bool:
    """保持原数据库错误分类；业务仅持有布尔结果。"""
    return isinstance(error, DatabaseError)


def is_storage_unavailable(error: BaseException) -> bool:
    """对应原 DatabaseError、PoolTimeout 捕获集合，不改变重试范围。"""
    return isinstance(error, (DatabaseError, PoolTimeout))
