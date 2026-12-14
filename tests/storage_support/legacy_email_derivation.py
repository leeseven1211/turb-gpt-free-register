"""只在隔离测试库构造迁移前子地址事实，不调用已退役的服务生成入口。"""
from core.storage import records as record_store
from core.storage.email import address_allocations as store
from core.storage.email import allocation_registration
from contextlib import contextmanager
from unittest.mock import patch
from tests.storage_support.isolation import require_isolated


def seed_legacy_inventory(source, count, request_id, *, parent_id=None, **allocation_options):
    """直接使用仓储构造历史未领取地址；返回实际存在的记录，不解释业务结果。"""
    require_isolated()
    allowed = {'inbox_profile_id', 'profile_factory', 'profile_validator', 'failure'}
    if set(allocation_options) - allowed:
        raise TypeError('历史邮箱夹具只接受固定分配选项')
    if source == 'outlook' and 'profile_factory' not in allocation_options:
        allocation_options['profile_factory'] = allocation_registration.outlook_profile
    request = {"request_id": request_id, "source": source, "count": count, "parent_id": parent_id}
    rows = []
    with record_store.transaction() as conn:
        for number in range(count):
            row = store.allocate_address(
                source=source, acquisition_id=None, owner_kind=None, owner_id=None,
                parent_id=parent_id, generation_key=f"legacy-fixture:{request_id}:{number}",
                generation_request=request, conn=conn, **allocation_options,
            )
            if row is None:
                break
            rows.append(row)
    return rows


def seed_legacy_generation_receipt(source, count, request_id, result, *, parent_id=None):
    """历史返回值由各用例明确给出，覆盖零结果和部分结果的不可变恢复。"""
    require_isolated()
    return record_store.insert_row(record_store.EMAIL_ADDRESS_GENERATION_REQUESTS, {
        "request_id": request_id, "source": source, "requested": count,
        "parent_id": parent_id, "result": dict(result),
    })


def allocate_legacy_outlook(*, acquisition_id: str, owner_kind: str, owner_id):
    """历史 Outlook 资料工厂只在隔离数据层接收锁定行与事务。"""
    require_isolated()
    return store.allocate_address(source='outlook', acquisition_id=acquisition_id,
        owner_kind=owner_kind, owner_id=owner_id,
        profile_factory=allocation_registration.outlook_profile)


@contextmanager
def forbid_outlook_profile():
    """观测退役入口不能创建路由；不把资料工厂交给普通测试。"""
    with patch.object(allocation_registration, 'outlook_profile',
                      side_effect=AssertionError('不能创建Outlook路由')):
        yield
