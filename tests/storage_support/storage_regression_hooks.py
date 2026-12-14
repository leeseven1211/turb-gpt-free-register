"""历史底层契约的有限测试钩子，原始句柄不进入普通测试。"""

from core import db
from core.storage import records
from core.storage.operations import schema, store
from tests.storage_support.isolation import require_isolated


def apply_registration_job_snapshots(payloads):
    require_isolated()
    return db._sync_table(records.JOBS, payloads)


def ensure_diagnostic_schema(domain_id):
    require_isolated()
    return schema._ensure_operation_schema(domain_id)


def warm_record_store():
    require_isolated()
    return records.init()


class InterruptedDiagnosticChunk:
    def __init__(self):
        from core.operations import bulk_mutation_worker

        self._original = bulk_mutation_worker._HANDLERS["task_diagnostic_correct"].callback
        self.calls = 0

    def __call__(self, chunk, parameters, *, conn):
        require_isolated()
        self.calls += 1
        value = self._original(chunk, parameters, conn=conn)
        if self.calls == 2:
            raise KeyboardInterrupt("分块提交前断开")
        return value


class ProjectionWriteFailure:
    def __init__(self):
        self._original = store._correct_registration_failure_projection

    def __call__(self, *args, **kwargs):
        require_isolated()
        self._original(*args, **kwargs)
        raise RuntimeError("模拟投影写入后失败")
