"""诊断维护的受限工作单元；连接和游标不越过存储边界。"""
from contextlib import contextmanager

from core.storage.operations import common, diagnostic_maintenance as storage
from core.storage.operations import diagnostic_manifests as manifests
from core.storage.operations import diagnostic_revisions as revisions
from core.storage.operations.diagnostic_correction_source import read_rule_events_cur
from core.storage.operations.diagnostic_history_sources import read_domain_events_cur


class DiagnosticWork:
    def __init__(self, connection):
        self.__handle = connection

    @property
    def __connection(self):
        if self.__handle is None:
            raise RuntimeError("存储工作单元已退出")
        return self.__handle

    def _invalidate(self):
        self.__handle = None

    def rule_events(self, run):
        with self.__connection.cursor() as cur:
            return read_rule_events_cur(cur, run)

    def domain_events(self, run):
        with self.__connection.cursor() as cur:
            return read_domain_events_cur(cur, run)

    def input_fingerprint(self, run):
        with self.__connection.cursor() as cur:
            return storage.input_fingerprint_cur(cur, run)

    def read_run(self, run_id, *, lock=False):
        with self.__connection.cursor() as cur:
            return storage.read_run_cur(cur, run_id, lock=lock)

    def terminal_ids(self, *, after, limit):
        with self.__connection.cursor() as cur:
            return storage.terminal_ids_cur(cur, after=after, limit=limit)

    def revision_run(self, audit_id):
        with self.__connection.cursor() as cur:
            return storage.revision_run_cur(cur, audit_id)

    def prepare_proposal(self, **kwargs):
        with self.__connection.cursor() as cur:
            return revisions.prepare_diagnostic_proposal_cur(cur, **kwargs)

    def prepare_restore(self, **kwargs):
        with self.__connection.cursor() as cur:
            return revisions.prepare_diagnostic_restore_cur(cur, **kwargs)

    def lock_batch(self, batch_key):
        with self.__connection.cursor() as cur:
            storage.lock_batch_cur(cur, batch_key)

    def find_manifest(self, batch_key, *, lock=False):
        with self.__connection.cursor() as cur:
            return manifests.find_cur(cur, batch_key, lock=lock)

    def save_manifest(self, value):
        with self.__connection.cursor() as cur:
            return manifests.save_cur(cur, value)

    def attach_manifest(self, manifest_id, **kwargs):
        with self.__connection.cursor() as cur:
            return manifests.attach_cur(cur, manifest_id, **kwargs)

    def manifest_entries(self, manifest_id, chunk):
        with self.__connection.cursor() as cur:
            return manifests.entries_cur(cur, manifest_id, chunk)

    def previous_change(self, key):
        with self.__connection.cursor() as cur:
            return storage.previous_change_cur(cur, key)

    def apply_correction(self, **kwargs):
        with self.__connection.cursor() as cur:
            return revisions.apply_diagnostic_correction_cur(cur, **kwargs)

    def submit_mutation(self, *args, **kwargs):
        from core.operations import bulk_mutation_worker
        from core.storage.operations.bulk_work import MutationSubmission
        return bulk_mutation_worker.submit_bulk_mutation(*args, **kwargs, conn=MutationSubmission(self.__connection))


@contextmanager
def maintenance_scope(*, readonly=False):
    with common._connect() as connection:
        if readonly:
            with connection.cursor() as cur:
                storage.set_readonly_cur(cur)
        work = DiagnosticWork(connection)
        try:
            yield work
        finally:
            work._invalidate()


def diagnostic_work(value):
    """兼容旧块回调参数；只在存储内部识别原连接。"""
    from core.storage.operations.bulk_work import BulkChunk
    if isinstance(value, BulkChunk):
        return value.diagnostics
    return value if isinstance(value, DiagnosticWork) else DiagnosticWork(value)


def manifest_summary(manifest_id):
    with common._connect() as connection, connection.cursor() as cur:
        row = manifests.get_cur(cur, manifest_id)
        return row, len(row['manifest']['entries']), storage.count_applied_cur(cur, row['batch_key'])
