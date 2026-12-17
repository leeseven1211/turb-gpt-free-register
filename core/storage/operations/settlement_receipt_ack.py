"""从已读取的持久回执生成原样确认；不读取当前任务快照。"""
from . import common
from .settlement_identity import _RECEIPT_VERSION, _digest, _protocol


def _acknowledgement(rows, intent, origin):
    """单项及集合入口共用同一份身份、冲突和完整性校验。"""
    if not rows:
        return None
    exact = next((dict(row) for row in rows if str(row['transition_id']) == str(intent.transition_id)), None)
    if exact is None:
        raise _protocol().OperationSettlementConflict('execution already handed off or Run already terminal')
    for field, expected in (
        ('domain_id', origin['domain_id']), ('run_id', origin['run_id']),
        ('run_uuid', origin['run_uuid']), ('execution_id', origin['execution_id']),
        ('permit_id', origin['permit_id']), ('ticket_id', origin['ticket_id']),
        ('transition_kind', intent.kind), ('request_digest', intent.request_digest),
        ('request_version', intent.version),
        ('receipt_version', _RECEIPT_VERSION), ('actual_version', _RECEIPT_VERSION),
    ):
        if str(exact.get(field)) != str(expected):
            raise _protocol().OperationSettlementConflict('settlement request identity conflict')
    actual = common._decode(exact['actual_result'])
    if not isinstance(actual, dict) or _digest(actual) != exact['actual_digest']:
        raise _protocol().OperationSettlementConflict('settlement actual result integrity conflict')
    result = dict(actual)
    result.update({key: exact.get(key) for key in (
        'receipt_uuid', 'transition_id', 'transition_kind', 'request_digest', 'actual_digest',
        'transition_event_id', 'transition_event_uuid', 'lease_disposition', 'task_projection_applied',
    )})
    result['receipt_id'] = int(exact['id'])
    result['actual_result'] = actual
    result['committed_at'] = common._row({'committed_at': exact.get('committed_at')})['committed_at']
    return result
