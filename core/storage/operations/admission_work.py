"""执行许可回调只获得明确领域能力，原始连接仅在此层持有。"""
from core.storage.operations import permits, admission_reads, store
from core.storage import runtime_config


class AdmissionWork:
    def __init__(self, connection, *, managed_limits=None):
        self.__handle = connection
        self.__children = []
        self.__managed_limits = managed_limits

    @property
    def __connection(self):
        if self.__handle is None:
            raise RuntimeError("存储工作单元已退出")
        return self.__handle

    def _invalidate(self):
        for child in self.__children:
            child.close()
        self.__children.clear()
        self.__managed_limits = None
        self.__handle = None

    def email_import_scope(self, batch_id):
        from core.storage.email.butler_import_work import EmailImportWork
        child = EmailImportWork(self.__connection, batch_id)
        self.__children.append(child)
        return child

    def active_execution_keys(self, *, prefix=None):
        return permits.active_execution_keys(prefix=prefix, conn=self.__connection)

    def lock_admission(self, *, schema=None):
        return permits.admission_lock(self.__connection, schema=schema)

    def policy_snapshot(self, keys):
        return runtime_config.read_snapshot(conn=self.__connection, keys=keys)

    def managed_batch_limit(self, run_id):
        if self.__managed_limits is not None:
            return self.__managed_limits.get(int(run_id))
        return admission_reads.read_managed_batch_limit(self.__connection, run_id)

    def managed_batch_limits(self, run_ids):
        if self.__managed_limits is not None:
            return {int(key): self.__managed_limits[int(key)] for key in run_ids
                    if int(key) in self.__managed_limits}
        return admission_reads.read_managed_batch_limits(self.__connection, run_ids)

    def claim_operation(self, run_id, *, execution_id, worker_pid):
        return store.claim_run(run_id, execution_id=execution_id, worker_pid=worker_pid,
                                    conn=self.__connection)

    def claim_dependency(self, dependency_id, *, initialize=False):
        return store.claim_task_dependency(dependency_id, initialize=initialize, conn=self.__connection)

    def claim_registration(self, job_id, *, execution_id):
        from core.storage import db_legacy
        return db_legacy.claim_job_for_execution(
            job_id, execution_id=execution_id, conn=self.__connection, admitted_row=True,
        )

    def account_tail_isolated(self, ticket, **kwargs):
        from core.storage.operations import settlements
        return settlements.account_tail_isolated(ticket, **kwargs, conn=self.__connection)

    def account_tails_isolated(self, checks, **kwargs):
        from core.storage.operations import settlements
        return settlements.account_tails_isolated(checks, **kwargs, conn=self.__connection)


def admission_work(value):
    return value if isinstance(value, AdmissionWork) else AdmissionWork(value)


def observe_waiting_many(requests, *, policy):
    return permits.observe_waiting_many(requests, policy=lambda connection: _callback(policy, connection))


def try_admit(*, policy, claim, **kwargs):
    return permits.try_admit(**kwargs, policy=lambda connection: _callback(policy, connection),
        claim=lambda connection, execution_id: _callback(claim, connection, execution_id))


def try_admit_managed_many(requests, *, prepare_policies, verify_scope, deadline,
                           owner, domain=None, soft_seconds=0.1, verify_group=None):
    from core.storage.operations import managed_admission
    return managed_admission._try_many(requests, prepare_policies=prepare_policies,
        verify_scope=verify_scope, deadline=deadline, owner=owner, domain=domain,
        soft_seconds=soft_seconds, verify_group=verify_group)


def resolve_managed_admission_outcome(results, *, deadline, domain=None):
    from core.storage.operations.managed_admission_recovery import _resolve
    return _resolve(results, deadline=deadline, domain=domain)


def policy_snapshot(*, conn=None, keys):
    if conn is not None:
        return admission_work(conn).policy_snapshot(keys)
    return runtime_config.read_snapshot(keys=keys)


def read_policy_snapshot(keys):
    from core.storage import postgres
    with postgres.connect() as connection:
        return AdmissionWork(connection).policy_snapshot(keys)


def operation_batch_worker_limit(batch_id):
    from core.storage import postgres
    with postgres.connect() as connection:
        return admission_reads.operation_batch_worker_limit(connection, batch_id)


def account_tail_isolated(ticket, *, conn=None, **kwargs):
    from core.storage.operations import settlements
    if conn is None:
        return settlements.account_tail_isolated(ticket, **kwargs)
    return admission_work(conn).account_tail_isolated(ticket, **kwargs)


def account_tails_isolated(checks, *, conn=None, **kwargs):
    from core.storage.operations import settlements
    if conn is None:
        return settlements.account_tails_isolated(checks, **kwargs)
    return admission_work(conn).account_tails_isolated(checks, **kwargs)


def dispatch_snapshot(keys, *, normalize):
    from core.storage import postgres
    permits.ensure_tables()
    with postgres.connect() as connection:
        snapshot = normalize(*AdmissionWork(connection).policy_snapshot(keys))
        usage = ({}, set()) if snapshot[2] else permits.dispatch_usage(connection)
        return snapshot, usage


from contextlib import contextmanager


@contextmanager
def admission_scope():
    with permits.admission_transaction() as connection:
        work = AdmissionWork(connection)
        try:
            yield work
        finally:
            work._invalidate()


def _callback(callback, connection, *args):
    work = AdmissionWork(connection)
    try:
        return callback(work, *args)
    finally:
        work._invalidate()
