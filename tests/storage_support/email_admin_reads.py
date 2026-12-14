"""邮箱列表测试的固定页码请求映射，查询对象留在隔离支撑层。"""
from core.storage import admin_repository
from tests.storage_support.isolation import require_isolated


def list_pool(*, page=None, page_size=None, filters=None):
    require_isolated()
    options = {}
    if page is not None:
        options['page'] = page
    if page_size is not None:
        options['page_size'] = page_size
    if filters is not None:
        options['filters'] = filters
    return admin_repository.list_email_pool(admin_repository.PageRequest(**options))
