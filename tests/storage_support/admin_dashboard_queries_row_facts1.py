"""管理总览的独立邮箱库存计数。"""

from core.storage import records
from tests.storage_support.isolation import require_isolated


def available_outlook_count():
    require_isolated()
    return records.count_rows(records.OUTLOOK_POOL, where="status=%s", params=("available",))
