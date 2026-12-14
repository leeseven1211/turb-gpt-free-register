"""业务执行和历史扫描使用的域身份，不公开连接地址。"""
from core.storage import postgres
from core.storage.database_identity import capture_database, resolve_database
from core.storage.operations import common


def retention_domain(days):
    return hash((postgres.database_url(), postgres.schema_name(), common._schema_name(), days))


def execution_schema():
    return postgres.schema_name()


def execution_database():
    """仅供旧 ExecutionContext 私有字段兼容，后续由域对象替代。"""
    return capture_database(postgres.database_url())


def enabled():
    return postgres.enabled()
