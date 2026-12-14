"""有界读取归档，在文件校验完成后用独立短事务复核并清理历史。"""
from __future__ import annotations

from sqlalchemy import Text, cast, delete, or_, select
from core.storage.orm.array_predicates import array_member
from core.storage.orm.operation_entities import DiagnosticManifest, DiagnosticRevision, OperationEvent, OperationTask
from core.storage.orm.operation_runtime_entities import OperationDependency
from core.storage.orm.operation_commands import operation_session
from core.storage.orm.operation_commands import rows as entity_rows
from core.storage.orm.legacy_task_entities import LegacyTask
from core.storage.orm.record_entities import record_model

from collections.abc import Callable
from contextlib import ExitStack, contextmanager
from datetime import timedelta
from time import monotonic

from psycopg.errors import DeadlockDetected, LockNotAvailable, QueryCanceled, SerializationFailure
from psycopg.rows import dict_row
from psycopg_pool import PoolTimeout

from core.operations import log_archive
from core.storage import postgres
from core.storage.operations import common, schema
from core.storage.operations.common import _table as table
from core.storage.operations.history_candidates import (  # noqa: F401
    ScanPosition,
    _candidate_page,
    _candidates,
    _eligible_batches,
    _eligible_tasks,
    _ids,
)
from core.storage.operations.history_sections import (  # noqa: F401
    Section,
    _crossed_task_ids,
    _primary_event_versions,
    _sections,
)

# File I/O has its own cancellation checkpoints. These deadlines apply only to SQL.
_TX_SECONDS = 2.0
_CANDIDATES = 32
_EVENT_ROWS = 1000
_PAGE_BYTES = 4 * 1024 * 1024
_READ_ROWS = 128
_SECTIONS = ("tasks", "runs", "events", "resources", "leases", "batch_items", "batches",
             "projection_queue", "dependencies",
             "diagnostic_revisions", "diagnostic_manifests")


class SnapshotChanged(Exception):
    """This file was not used to delete any rows."""


@contextmanager
def _database():
    # A timeout during COMMIT can mean its reply was lost. Only classify checkout
    # or statement deadlines inside the transaction as known, retryable rollbacks.
    with ExitStack() as stack:
        try:
            conn = stack.enter_context(postgres.connect(row_factory=dict_row, deadline=monotonic() + _TX_SECONDS))
        except (PoolTimeout, TimeoutError) as exc:
            raise SnapshotChanged from exc
        try:
            yield conn
        except (LockNotAvailable, QueryCanceled, DeadlockDetected, SerializationFailure, TimeoutError) as exc:
            raise SnapshotChanged from exc


def _event_piece(task_ids):
    """普通事件按原行数和字节限制取页，主证据随最后一段的 Run 归档。"""
    versions = []
    size = 0
    with _database() as conn, conn.cursor() as cur:
        primary = _primary_event_versions(cur, task_ids)
        for task_id in task_ids:
            cur.execute(f"""SELECT id, xmin::text AS version, octet_length(row_to_json(e)::text) AS size
                FROM {table('operation_events')} e WHERE task_id=%s AND NOT (id=ANY(%s::bigint[]))
                ORDER BY id LIMIT %s""", (task_id, list(primary), _EVENT_ROWS + 1 - len(versions)))
            for row in cur.fetchall():
                if len(versions) == _EVENT_ROWS or (versions and size + row['size'] > _PAGE_BYTES):
                    return versions, True
                versions.append((row['id'], row['version']))
                size += row['size']
        if primary and versions:
            if len(primary) + len(versions) > _EVENT_ROWS:
                return versions, True
            cur.execute(f"SELECT sum(octet_length(row_to_json(e)::text)) AS size "
                        f"FROM {table('operation_events')} e WHERE id=ANY(%s)", (list(primary),))
            if size + (cur.fetchone()['size'] or 0) > _PAGE_BYTES:
                return versions, True
        # 只余主证据时即使超过普通页预算也要完成；Section.pages 依旧分多页读取正文。
        versions.extend(primary.items())
    return versions, False


class Piece:
    def __init__(self, candidates, empty_batches, cutoff, event_versions, partial):
        self.task_ids = _ids(candidates)
        self.empty_batches = set(empty_batches)
        self.batch_ids = sorted({r['batch_id'] for r in candidates if r['batch_id']} | set(empty_batches))
        self.sources = {r['source_system'] for r in candidates}
        self.native_ids = {r['id'] for r in candidates if r['source_system'] == 'native_operations'}
        self.cutoff = cutoff
        self.event_ids = [key for key, _ in event_versions]
        self.partial = partial
        self.sections = _sections(self.task_ids, self.batch_ids, self.event_ids)
        self.expected = {'events': {(key,): version for key, version in event_versions}}
        self.native_logs = set()
        self.raw_bytes = 0
        # Preserve the task and Run identity from BEFORE entering user/file code, even for an event-only file.
        with _database() as conn, conn.cursor() as cur:
            for name in ('runs', 'tasks', 'batches', 'diagnostic_revisions', 'diagnostic_manifests'):
                self.expected[name] = self.sections[name].versions(cur)
            if self.expected['tasks'] != {(row['id'],): row['version'] for row in candidates}:
                raise SnapshotChanged
            if set(self.expected['batches']) != {(i,) for i in self.batch_ids}:
                raise SnapshotChanged

    def archive(self, days, archive, archive_stream, checkpoint, check_cancel):
        done = set()

        def rows(name):
            checkpoint()
            if not self.partial or name == 'events':
                section = self.sections[name]
                versions = {}
                expected = self.expected.get(name)
                for page in section.pages():
                    for row in page:
                        checkpoint()
                        key = section.key(row)
                        version = row.pop('_version')
                        if expected is not None and expected.get(key) != version:
                            raise SnapshotChanged
                        versions[key] = version
                        self.raw_bytes += row.pop('_bytes')
                        row.pop('_total')
                        if name == 'runs' and row['task_id'] in self.native_ids and row.get('log_file'):
                            self.native_logs.add(row['log_file'])
                        yield common._row(row)
                if expected is not None and expected != versions:
                    raise SnapshotChanged
                self.expected[name] = versions
            done.add(name)

        metadata = dict(version=1, created_at=common._now().isoformat(), cutoff=self.cutoff.isoformat(), retention_days=days)
        streams = {name: rows(name) for name in _SECTIONS}
        try:
            if archive_stream is None:
                receipt = archive({**metadata, **{k: list(v) for k, v in streams.items()}})
            else:
                receipt = archive_stream(metadata, streams, check_cancel=check_cancel)
            if done != set(_SECTIONS):
                raise RuntimeError('归档分段未完整读取')
            return receipt
        finally:
            for stream in streams.values():
                stream.close()

    def _check(self, cur, name, *, lock=True):
        expected = self.expected[name]
        if self.sections[name].versions(cur, lock=lock, limit=len(expected)+1) != expected:
            raise SnapshotChanged

    def _lock_sources(self, cur):
        # The legacy identities are text, with no FK. Lock matching rows; fence absent identities too.
        for source in ('registration_jobs', 'account_action_tasks'):
            if source not in self.sources:
                continue
            wanted = [r['source_id'] for r in entity_rows(cur.connection, select(OperationTask.source_id).where(
                array_member(OperationTask.id, self.task_ids), OperationTask.source_system == source,
            ).distinct())]
            model = LegacyTask if source == 'account_action_tasks' else record_model(common.record_store.JOBS)
            held = entity_rows(cur.connection, select(model.id).where(array_member(cast(model.id, Text), wanted)).order_by(
                model.id,
            ).with_for_update(read=True, nowait=True))
            if len(held) != len(wanted):
                cur.execute(f"LOCK TABLE {table(source)} IN SHARE MODE NOWAIT")

    def commit(self, checkpoint, receipt=None):
        with _database() as conn, conn.cursor() as cur:
            # Keep simultaneous maintenance and non-FK writers out only for the short delete transaction.
            if self.task_ids:
                cur.execute(f"LOCK TABLE {table('operation_task_dependencies')} IN SHARE MODE NOWAIT")
                if self.expected['runs']:
                    cur.execute(f'LOCK TABLE {common._permit_table()} IN SHARE MODE NOWAIT')
            self._check(cur, 'runs')
            self._check(cur, 'tasks')
            # Run 锁排除追加修订；逐行版本集合同时核验数量、最大版本及前后快照。
            self._check(cur, 'diagnostic_revisions')
            self._check(cur, 'diagnostic_manifests')
            # The Task FK prevents later inserts. Do not acquire a newly discovered Run after its Task.
            self._check(cur, 'runs', lock=False)
            if self.partial and not _primary_event_versions(cur, self.task_ids).keys().isdisjoint(self.event_ids):
                # 选页到建立 Run 基线期间，普通事件也可能被更正为当前主证据。
                raise SnapshotChanged
            self._lock_sources(cur)
            self._check(cur, 'events')
            if not self.partial:
                self._check(cur, 'batches')
                for name in ('projection_queue', 'resources', 'leases', 'batch_items', 'dependencies'):
                    self._check(cur, name)
            else:
                # Lease renewal can turn an expired lease into an active one without changing its Run.
                self.sections['leases'].versions(cur, lock=True)
            cur.execute(_eligible_tasks() + ' AND task.id=ANY(%s)', (self.cutoff, self.task_ids))
            if set(_ids(cur.fetchall())) != set(self.task_ids):
                raise SnapshotChanged
            if _crossed_task_ids(cur, self.task_ids, self.event_ids, self.partial):
                raise SnapshotChanged
            checkpoint()
            log_archive.validate_receipt(receipt, checkpoint, content=False)
            if self.event_ids:
                if _delete_rows(cur, OperationEvent, array_member(OperationEvent.id, self.event_ids)) != len(self.event_ids):
                    raise SnapshotChanged
            deleted_tasks = deleted_batches = 0
            if not self.partial:
                # An insert between event selection and locking the parent must never be cascade-deleted.
                # Legacy cross-linked rows may also be reached through the independent Run foreign key.
                run_ids = [k[0] for k in self.expected['runs']]
                if entity_rows(cur.connection, select(OperationEvent.id).where(or_(
                    array_member(OperationEvent.task_id, self.task_ids), array_member(OperationEvent.run_id, run_ids),
                )).limit(1)):
                    raise SnapshotChanged
                for name in ('diagnostic_revisions', 'diagnostic_manifests'):
                    ids = [key[0] for key in self.expected[name]]
                    model = DiagnosticRevision if name == 'diagnostic_revisions' else DiagnosticManifest
                    if _delete_rows(cur, model, array_member(model.id, ids)) != len(ids):
                        raise SnapshotChanged
                dependency_ids = [key[0] for key in self.expected['dependencies']]
                _delete_rows(cur, OperationDependency, array_member(OperationDependency.id, dependency_ids), OperationDependency.status == 'completed')
                deleted_tasks = _delete_rows(cur, OperationTask, array_member(OperationTask.id, self.task_ids))
                cur.execute(f"""WITH eligible AS ({_eligible_batches()} AND b.id=ANY(%s))
                    DELETE FROM {table('operation_batches')} target USING eligible
                    WHERE target.id=eligible.id RETURNING target.id""", (self.cutoff, self.batch_ids))
                removed = set(_ids(cur.fetchall()))
                if deleted_tasks != len(self.task_ids) or not self.empty_batches.issubset(removed):
                    raise SnapshotChanged
                deleted_batches = len(removed)
            checkpoint()
            log_archive.validate_receipt(receipt, checkpoint, content=False)
        return deleted_tasks, deleted_batches


def _delete_rows(cur, model, *conditions):
    with operation_session(cur.connection) as session:
        return session.execute(delete(model).where(*conditions), execution_options={'synchronize_session': False}).rowcount


def cleanup_terminal_history(*, retention_days: int, limit: int = 500, archive=None, archive_stream=None,
                             check_cancel: Callable | None = None, after: ScanPosition | None = None) -> dict:
    if check_cancel is not None and not callable(check_cancel):
        raise ValueError('归档取消检查必须可调用')
    checkpoint = check_cancel or (lambda: None)
    checkpoint()
    days = int(retention_days or 0)
    if days <= 0:
        return dict(deleted_tasks=0, deleted_batches=0, disabled=True)
    if (archive is None) == (archive_stream is None) or not callable(archive or archive_stream):
        raise ValueError('任务中心清理必须提供一个归档回调')
    schema.init_operation_schema()
    cutoff = common._now() - timedelta(days=days)
    result = dict(deleted_tasks=0, deleted_batches=0, deleted_events=0, cutoff=cutoff.isoformat())
    try:
        candidates, batches, busy, cursor = _candidates(
            cutoff, max(1, min(_CANDIDATES, int(limit or 500))), after,
        )
        result.update(busy_tasks=busy, next_cursor=cursor)
        event_versions, partial = [], False
        while candidates:
            task_ids = _ids(candidates)
            event_versions, partial = _event_piece(task_ids)
            with _database() as conn, conn.cursor() as cur:
                crossed = _crossed_task_ids(cur, task_ids, [key for key, _ in event_versions], partial)
            if not crossed:
                break
            result['inconsistent_tasks'] = result.get('inconsistent_tasks', 0) + len(crossed)
            candidates = [r for r in candidates if r['id'] not in crossed]
            event_versions, partial = [], False
        if not candidates and not batches:
            return result
        piece = Piece(candidates, batches, cutoff, event_versions, partial)
        checkpoint()
        receipt = piece.archive(days, archive, archive_stream, checkpoint, check_cancel)
        checkpoint()
        log_archive.validate_receipt(receipt, checkpoint)
        deleted_tasks, deleted_batches = piece.commit(checkpoint, receipt)
    except (SnapshotChanged, log_archive.LogSnapshotChanged):
        result['retry'] = True
        return result
    return dict(result, deleted_tasks=deleted_tasks, deleted_batches=deleted_batches, deleted_events=len(piece.event_ids),
                archive=receipt, native_log_files=sorted(piece.native_logs), has_more=True, raw_bytes=piece.raw_bytes)
