"""用合成连接观测领取谓词与事务复用，不向业务测试返回句柄或 SQL。"""
from unittest.mock import patch
from core.storage.accounts import plan_claims, plan_submission


def observe_plan_claim():
    connection = object()
    with patch.object(plan_claims.records, 'patch_rows_where_returning',
                      return_value=[{'id': 9}]) as update:
        result = plan_submission.claim_many(connection, [9, 10],
                                            queued_at='synthetic', retry=True)
    arguments = update.call_args.kwargs
    return {
        'result': result,
        'call_count': update.call_count,
        'same_connection': arguments['conn'] is connection,
        'account_ids': arguments['params'][0],
        'has_conjunction': 'AND' in arguments['where'],
        'http_status': arguments['changes']['plan_check_http_status'],
    }
