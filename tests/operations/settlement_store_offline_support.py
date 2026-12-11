"""构造稳定的离线结算测试域和原始意图。"""
from __future__ import annotations

import hashlib
import json

from core.operations.settlement_contracts import seal_intent


_UNIT_DOMAIN_ID=hashlib.sha256(json.dumps(
    ['postgresql://unit.invalid/not-contacted','test_origin','test_origin'],
    ensure_ascii=True,separators=(',',':')).encode()).hexdigest()


def make_intent(kind='terminal', *, execution='exec-1', transition='transition-1', **payload):
    origin = {'domain_id':_UNIT_DOMAIN_ID, 'operation_schema':'test_origin', 'permit_schema':'test_origin',
              'run_id':1, 'run_uuid':'run-one', 'task_id':1, 'execution_id':execution,
              'permit_id':f'permit-{execution}', 'ticket_id':f'ticket-{execution}',
              'lease_requirement':'accountless'}
    return seal_intent(kind=kind, origin=origin, payload=payload or {'status':'success'}, transition_id=transition)
