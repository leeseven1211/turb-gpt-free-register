"""单个邮箱的库存操作及已提交变更的兼容导出。"""
from __future__ import annotations

from core.operations.contracts import BulkItemResult
from core.storage.email import bulk_mutations


class InvalidPoolMutation(ValueError):
    """邮箱库存请求未通过写入校验。"""


def update_status(source: str, email: str, status: str, note=None) -> BulkItemResult:
    try:
        results = bulk_mutations.update_status_many([{"source": source, "email": email}], status, note)
    except ValueError as exc:
        raise InvalidPoolMutation(str(exc)) from exc
    item = results[0]
    if item.status == "updated":
        schedule_pool_exports(results)
    return item


def delete(source: str, email: str) -> BulkItemResult:
    try:
        results = bulk_mutations.delete_many([{"source": source, "email": email}])
    except ValueError as exc:
        raise InvalidPoolMutation(str(exc)) from exc
    item = results[0]
    if item.status == "updated":
        schedule_pool_exports(results)
    return item


def schedule_pool_exports(items):
    from core.storage import compat_export
    kinds = {'generic_api': 'generic_api_emails', 'cloudflare_domain': 'domain_emails'}
    changed_sources = set()
    for item in items:
        status = item.get('status') if isinstance(item, dict) else item.status
        data = item.get('data') if isinstance(item, dict) else item.data
        if status == 'updated' and isinstance(data, dict):
            changed_sources.add(data.get('source'))
    for source in sorted(changed_sources & kinds.keys()):
        compat_export.schedule(kinds[source])
