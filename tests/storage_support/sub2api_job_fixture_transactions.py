"""Sub2API 测试关联在同一事务中逐项恢复，返回独立结果。"""
from core.storage import records, sub2api
from tests.storage_support.isolation import require_isolated


def link_targets_database_3(credential, generation, targets):
    require_isolated()
    results = []
    with records.transaction() as conn:
        for target in targets:
            results.append(sub2api.restore_manual_association(
                conn, credential_id=credential["id"], backend="backend-a", generation=generation,
                remote_account_id=target,
            ))
    return results
