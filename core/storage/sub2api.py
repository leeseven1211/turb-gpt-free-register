"""Sub2API 补传仓储的调用入口。"""

from core.storage import sub2api_associations as associations
from core.storage.sub2api_confirmation import confirm_sync as confirm_sync
from core.storage.sub2api_job_execution import (
    begin as begin,
    cancel as cancel,
    finish as finish,
    rename_reference as rename_reference,
    requeue_generation as requeue_generation,
)
from core.storage.sub2api_job_model import (
    ACTIVE as ACTIVE,
    _cancelled_replacement as _cancelled_replacement,
    _public as _public,
    _table as _table,
    credential_generation as credential_generation,
)
from core.storage.sub2api_job_queue import (
    enqueue_due as enqueue_due,
    has_dispatch_requests as has_dispatch_requests,
    job_counts as job_counts,
    list_jobs as list_jobs,
    queue as queue,
)
from core.storage.sub2api_repairs import (
    _REPAIR_FIELDS as _REPAIR_FIELDS,
    _repair_lock_key as _repair_lock_key,
    _repair_row as _repair_row,
    _repair_targets as _repair_targets,
    get_repair as get_repair,
    list_repairs as list_repairs,
    repair_lock as repair_lock,
    save_repair as save_repair,
)
from core.storage.sub2api_schema import init as init

association_policy = associations.association_policy
disconnect_target = associations.disconnect_target
list_association_targets = associations.list_association_targets
restore_manual_association = associations.restore_manual_association

# 业务层只使用命名的修复策略入口；旧内部名称供存储实现兼容。
repair_fields = _REPAIR_FIELDS
repair_targets = _repair_targets
