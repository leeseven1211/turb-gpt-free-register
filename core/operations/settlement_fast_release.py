"""正常账号的本地演员全部停止后，在精确许可事务中移交并归还。"""
from . import permit_handoff
from .execution_context import ExecutionContext
from .settlement_contracts import OperationSettlementPending


def progress(owner, item):
    """返回是否接管本轮；空提示只是选择入口，释放仍由存储的新快照裁决。"""
    with owner._CONDITION:
        pending = item._handoff_release_pending
        hint = item._receipt.get('blocking_count_hint') if item._receipt is not None else None
        selected = pending or type(hint) is int and hint == 0
        if (not selected or type(item.execution) is not ExecutionContext
                or not item.release_requested or not item.callback_exited or item.callback_active
                or item._blocked_error or item._reconcile_required or item._disposition is not None):
            return False
        if not permit_handoff._normal_receipt(item, item.execution):
            if pending:
                raise OperationSettlementPending('settlement_permit_unconfirmed')
            return False
        if item._resource_mutations or (item._scope_error and not pending):
            return False
        if (any(not owner._lease_confirmed(lease) for lease, _ in item._leases)
                or any(cleanup.blocking and not owner._cleanup_confirmed(cleanup) for cleanup in item._cleanups)):
            return False
        item.error_code = ''
        item.inflight = False
        item._release_inflight = item._handoff_release_inflight = True
        item.stage = 'permit'
        owner._update_admission()
    try:
        with owner._operation_deadline() as deadline:
            owner._release_execution(item.execution, item.reason, deadline, handoff=True)
        with owner._CONDITION:
            if getattr(item.execution, 'released', False):
                item.released = True
                item.stage = 'released'
                owner._EXPECTED.discard(owner._key(item.execution, item.ticket))
                return True
            code = getattr(item.execution, '_permit_release_error_code', '')
            if item._handoff_release_pending or code:
                if code in owner._PERMANENT_CODES:
                    item.error_code = item._blocked_error = code
                    item.attempts += 1
                raise OperationSettlementPending('settlement_permit_unconfirmed')
            # 仍然活跃的许可没有获得释放授权，撤销提示后恢复原阻塞清理。
            item._durable_pending = True
            item._receipt = owner._freeze({key: value for key, value in item._receipt.items()
                                          if key != 'blocking_count_hint'})
            item.next_attempt = owner.time.monotonic() + .05
            return True
    finally:
        with owner._CONDITION:
            item._release_inflight = False
            item._handoff_release_inflight = item._handoff_release_pending
            owner._update_admission(permit_released=item.released)
            owner._CONDITION.notify_all()
