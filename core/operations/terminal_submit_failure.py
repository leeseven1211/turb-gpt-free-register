"""跨调用线程传递有限失败事实，不共享异常对象或私有错误原文。"""
from dataclasses import dataclass
import re

from .settlement_contracts import OperationSettlementConflict, OperationSettlementFenced, OperationSettlementPending


class TerminalBatchStorageFailure(RuntimeError):
    def __init__(self, sqlstate):
        self.sqlstate = sqlstate
        super().__init__('terminal_batch_storage_failed')


@dataclass(frozen=True)
class _Failure:
    kind: str
    sqlstate: str = ''

    @classmethod
    def capture(cls, error, *, single=False):
        if single and isinstance(error, OperationSettlementConflict):
            return cls('conflict')
        if single and isinstance(error, OperationSettlementFenced):
            return cls('fenced')
        try:
            state = getattr(error, 'sqlstate', None)
        except BaseException:
            return cls('pending')
        if isinstance(error, Exception) and isinstance(state, str) and re.fullmatch('[A-Z0-9]{5}', state):
            return cls('storage', state)
        return cls('pending')

    def exception(self):
        if self.kind == 'conflict':
            return OperationSettlementConflict('terminal_batch_conflict')
        if self.kind == 'fenced':
            return OperationSettlementFenced('terminal_batch_fenced')
        if self.kind == 'storage':
            return TerminalBatchStorageFailure(self.sqlstate)
        return OperationSettlementPending('terminal_batch_submission_pending')
