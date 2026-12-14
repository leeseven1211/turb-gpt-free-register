"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations

import core.email.email_butler.manual_import as legacy


def reconcile_interrupted():
    """启动时标记已中断批次，保留原地址供显式续跑，不发起远端交接。"""
    recovered = 0
    rows = legacy.store.running_batches()
    for row in rows:
        if row.get('dispatch_requested') is True:
            # Accepted but not claimed requests survive Web/Worker restart.
            continue
        if legacy._batch_owner_active(row):
            continue
        with legacy.concurrency.admission_transaction() as conn:
            legacy.record_store.advisory_xact_lock(conn, 'butler-manual-import:' + row['batch_id'])
            current = legacy.store.batch(row['batch_id'], conn=conn)
            active = legacy.concurrency.active_execution_keys(prefix=f"butler-import:{row['batch_id']}:", conn=conn)
            if (active or current.get('worker_execution_id') != row.get('worker_execution_id')
                    or current['status'] != 'running'):
                continue
            states = [item['status'] for item in legacy.store.items(row['batch_id'], conn=conn)]
            complete = all(state in {'imported', 'skipped'} for state in states)
            legacy.record_store.patch_row(legacy.record_store.EMAIL_BUTLER_IMPORT_BATCHES, current['id'],
                                   {'status': 'completed' if complete else 'partial',
                                    'worker_owner': None, 'worker_execution_id': None,
                                    'error_code': None if complete else 'import_interrupted'}, conn=conn)
            recovered += 1
    return recovered



def _batch_owner_active(batch):
    execution_id = str(batch.get('worker_execution_id') or '')
    if execution_id in legacy._FINISHED_BATCH_EXECUTIONS:
        return False
    owner = batch.get('worker_owner')
    return bool(owner and legacy.concurrency.owner_liveness(owner) != 'exited')



def _claim_batch_owner(batch_id):
    """短事务固定协调者身份，等待业务许可时不借用数据库连接。"""
    if legacy._DISPATCH_STOP.is_set() or not legacy._execution_allowed():
        return None
    from core.runtime import process
    managed = process.get_runtime_context() is not None
    previous = legacy.store.batch(batch_id)
    if managed and previous.get('dispatch_requested') is not True:
        return None
    if previous['status'] == 'cancelled' or legacy._batch_owner_active(previous):
        return None
    owner = {**legacy.current_owner(), 'thread_id': legacy.threading.get_ident()}
    with legacy.record_store.transaction() as conn:
        legacy.record_store.advisory_xact_lock(conn, 'butler-manual-import:' + batch_id)
        batch = legacy.store.batch(batch_id, conn=conn)
        if (legacy._DISPATCH_STOP.is_set() or not legacy._execution_allowed()
                or managed and batch.get('dispatch_requested') is not True
                or batch['status'] == 'cancelled'
                or batch.get('worker_execution_id') != previous.get('worker_execution_id')):
            return None
        execution_id = legacy.uuid.uuid4().hex
        legacy.record_store.patch_row(legacy.record_store.EMAIL_BUTLER_IMPORT_BATCHES, batch['id'],
                               {'worker_owner': owner, 'worker_execution_id': execution_id,
                                'dispatch_requested': False}, conn=conn)
        batch.update(worker_owner=owner, worker_execution_id=execution_id)
        return batch



def _release_batch_owner_record(batch):
    with legacy.record_store.transaction() as conn:
        legacy.record_store.advisory_xact_lock(conn, 'butler-manual-import:' + batch['batch_id'])
        legacy.record_store.claim_row(legacy.record_store.EMAIL_BUTLER_IMPORT_BATCHES, batch['id'],
            changes={'worker_owner': None, 'worker_execution_id': None},
            guard="data->>'worker_execution_id' = %s",
            guard_params=(str(batch['worker_execution_id']),), conn=conn)



def _release_batch_owner(batch):
    execution_id = str(batch['worker_execution_id'])
    with legacy._DISPATCH_LOCK:
        legacy._FINISHED_BATCH_EXECUTIONS.add(execution_id)
    try:
        legacy._release_batch_owner_record(batch)
        legacy._FINISHED_BATCH_EXECUTIONS.discard(execution_id)
    except Exception:
        with legacy._DISPATCH_LOCK:
            legacy._OWNER_RELEASE_PENDING[execution_id] = dict(batch)
        legacy.notify_dispatch()



def _patch_item(item_id, changes, *, conn=None):
    legacy.store.patch_item(item_id, changes, conn=conn)



def _batch_error_code(error):
    """区分数据库、本地任务和固定远端连接异常，不把任意异常误报为配置失效。"""
    from core.storage.email.errors import DatabaseError as PostgresError

    if isinstance(error, PostgresError):
        return 'import_storage_unavailable'
    if isinstance(error, legacy.concurrency.ConcurrencyStoreUnavailable):
        return 'scheduler_store_unavailable'
    if isinstance(error, legacy.concurrency.ConcurrencyPolicyError):
        return error.code
    if isinstance(error, legacy.RemoteError):
        return 'butler_remote_unavailable'
    code = str(getattr(error, 'code', '') or str(error).partition(':')[0])
    if code in {'fixed_route_unavailable', 'email_derivation_profile_unavailable'}:
        return 'fixed_route_unavailable'
    if code == 'handoff_contract_unsupported' or getattr(error, 'error_code', ''):
        return code
    return 'import_internal_error'



def _record_item_error(item, error_code, *, rejected=False):
    # 旧交接结果尚未确认时，后续拒绝不能抹掉先前可能已成功的事实。
    definite = rejected and item['status'] == 'pending'
    legacy._patch_item(item['id'], {'status': 'failed' if definite else 'unknown', 'error_code': error_code})



def _wait_import_execution(batch, suffix, claim):
    """容量不足仅等待，不提交远端、不改变重试计数或交接意图。"""
    from core.storage.email.errors import DatabaseError as PostgresError
    from core.storage.email.errors import PoolTimeout

    key = f"butler-import:{batch['batch_id']}:{suffix}"
    last_reasons = None

    def claim_active(conn, execution_id):
        # 并发准入已持有并发锁，再取批次锁；终止仅取批次锁，保持锁顺序一致。
        legacy.record_store.advisory_xact_lock(conn, 'butler-manual-import:' + batch['batch_id'])
        if (legacy._DISPATCH_STOP.is_set() or not legacy._execution_allowed()
                or legacy.store.batch(batch['batch_id'], conn=conn)['status'] == 'cancelled'):
            return None
        return claim(conn, execution_id)

    while True:
        if legacy._DISPATCH_STOP.is_set() or not legacy._execution_allowed():
            return None
        try:
            # 容量不足时不会进入 claim，也需要让显式终止及时结束等待。
            if legacy.store.batch(batch['batch_id'])['status'] == 'cancelled':
                return None
            admitted = legacy.concurrency.try_admit_and_claim(
                execution_key=key, task_type='email_import', claim=claim_active,
                batch_key=f"butler-import:{batch['batch_id']}", batch_limit=4,
                metadata={'source_system': 'email_butler_import_batches', 'source_id': batch['batch_id']},
            )
        except (legacy.concurrency.ConcurrencyStoreUnavailable, legacy.concurrency.ConcurrencyPolicyError) as error:
            admitted = legacy.concurrency.AdmissionResult(blocked_by=(error.code,))
        except (PostgresError, PoolTimeout):
            admitted = legacy.concurrency.AdmissionResult(blocked_by=('scheduler_store_unavailable',))
        if admitted.context is not None:
            if last_reasons:
                try:
                    legacy._patch_active_batch(batch, {'concurrency_blocked_by': []})
                except Exception:
                    legacy.logger.warning('Butler 已获准执行，等待原因暂未清除')
            return admitted.context
        if 'not_claimable' in admitted.blocked_by:
            return None
        reasons = list(admitted.blocked_by)
        if reasons != last_reasons:
            try:
                legacy._patch_active_batch(batch, {'concurrency_blocked_by': reasons})
                last_reasons = reasons
            except Exception:
                # 数据库失联时保持原执行意图，恢复连接后继续等待同一许可。
                pass
        legacy.threading.Event().wait(0.25)



def _run_batch(batch_id):
    from core.storage.email.errors import DatabaseError as PostgresError
    from core.storage.email.errors import PoolTimeout

    while True:
        if legacy._DISPATCH_STOP.is_set() or not legacy._execution_allowed():
            return
        try:
            batch = legacy._claim_batch_owner(batch_id)
            break
        except (PostgresError, PoolTimeout, legacy.concurrency.ConcurrencyStoreUnavailable):
            # 刚创建的持久批次不能因领取 owner 时短暂失联留下无人执行的 running。
            legacy.logger.warning('Butler 等待数据库恢复后领取原批次协调权')
            legacy.threading.Event().wait(1)
    if batch is None:
        return
    try:
        from core.email.email_butler.manual_import_v2 import run_batch
        run_batch(batch)
        states = [item['status'] for item in legacy.store.items(batch_id)]
        complete = all(state in {'imported', 'skipped'} for state in states)
        legacy._patch_active_batch(batch, {'status': 'completed' if complete else 'partial', 'error_code': None})
    except Exception as exc:
        error_code = legacy._batch_error_code(exc)
        if legacy._patch_active_batch(batch, {'status': 'partial', 'error_code': error_code}):
            legacy.logger.warning('Butler 手动导入已暂停，原批次已保留：%s（%s）', error_code, type(exc).__name__)
    finally:
        legacy._release_batch_owner(batch)
