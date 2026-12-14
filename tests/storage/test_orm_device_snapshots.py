"""设备快照试点的查询次数、旧表和跨 schema 行为。"""
import os
import time
from unittest.mock import patch

from psycopg import errors
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from core.storage import postgres as pg
from core.storage.orm.device_snapshots import DeviceSnapshot
from core.storage.orm.session import orm_session
from tests.storage import test_device_snapshots as fixtures
from tests.storage.test_query_efficiency import _QueryCounter
from tests.support_pg import PostgresTestCase, drop_schema, temporary_schema_name


class ORMDeviceSnapshotTests(PostgresTestCase):
    def setUp(self):
        fixtures.DeviceSnapshotStoreTests.setUp(self)
        self.store.init()
        # 冷启动方言探测单独验证，热路径 SQL 次数与旧实现一致。
        self.store.load_registration_snapshot(self.account_id, self.email)

    def test_read_and_write_query_counts_stay_constant(self):
        with pg.connect() as conn:
            with _QueryCounter() as count:
                self.store.save_snapshot(self.account_id, self.email, self.snapshot, conn=conn)
            self.assertEqual(3, count.count)
            with _QueryCounter() as count:
                loaded = self.store.load_registration_snapshot(self.account_id, self.email, conn=conn)
            self.assertEqual(1, count.count)
            self.assertEqual('device-fixture', loaded['device_id'])
            with _QueryCounter() as count:
                repeated = self.store.save_snapshot(self.account_id, self.email, self.snapshot, conn=conn)
            self.assertEqual(2, count.count)
            self.assertFalse(repeated['created'])

    def test_existing_schema_maps_without_automatic_ddl(self):
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        with pg.connect() as conn:
            with conn.cursor() as cur:
                cur.execute('SET TRANSACTION READ ONLY')
            with _QueryCounter() as count:
                loaded = self.store.load_registration_snapshot(self.account_id, self.email, conn=conn)
            self.assertEqual(1, count.count)
            self.assertIsNotNone(loaded)

    def test_schema_translation_does_not_reuse_another_tenants_rows(self):
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        other = temporary_schema_name('orm_snapshot_other')
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f'CREATE SCHEMA {pg.quote_identifier(other)}')
            cur.execute(f'CREATE TABLE {pg.quote_identifier(other)}.account_device_snapshots '
                        f'(LIKE {pg.qualified("account_device_snapshots")} INCLUDING DEFAULTS)')
        try:
            with patch.dict(os.environ, TURB_DB_SCHEMA=other):
                with pg.connect() as conn, orm_session(conn) as session:
                    self.assertEqual([], list(session.scalars(select(DeviceSnapshot))))
            with pg.connect() as conn, orm_session(conn) as session:
                entities = list(session.scalars(select(DeviceSnapshot)))
                self.assertEqual(1, len(entities))
                self.assertEqual(self.account_id, entities[0].account_id)
        finally:
            drop_schema(other)

    def test_new_evidence_is_flushed_as_a_mapped_entity(self):
        mapped = []

        def capture(session, flush_context, instances):
            mapped.extend(type(entity).__name__ for entity in session.new)

        event.listen(Session, 'before_flush', capture)
        try:
            self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        finally:
            event.remove(Session, 'before_flush', capture)
        self.assertEqual(['DeviceSnapshot'], mapped)

    def test_operation_and_metadata_reads_use_loaded_mapped_entities(self):
        snapshot = dict(self.snapshot, capture_kind='operation', operation='refresh_at')
        self.store.save_snapshot(self.account_id, self.email, snapshot)
        mapped = []

        def capture(state):
            if state.is_select and state.bind_mapper is not None:
                mapped.append(state.bind_mapper.class_.__name__)

        event.listen(Session, 'do_orm_execute', capture)
        try:
            loaded = self.store.load_latest_operation_snapshot(self.account_id, self.email)
            metadata = self.store.list_snapshot_metadata(self.account_id, self.email)
        finally:
            event.remove(Session, 'do_orm_execute', capture)
        self.assertEqual('refresh_at', loaded['operation'])
        self.assertEqual(1, len(metadata))
        self.assertEqual(['DeviceSnapshot', 'DeviceSnapshot'], mapped)

    def test_account_lock_wait_uses_the_shared_deadline_and_rolls_back(self):
        with pg.connect() as owner, owner.cursor() as cur:
            cur.execute(f'SELECT id FROM {pg.qualified("registered_accounts")} WHERE id=%s FOR UPDATE',
                        (self.account_id,))
            with self.assertRaises((errors.QueryCanceled, errors.LockNotAvailable)):
                with pg.connect(deadline=time.monotonic() + .2) as contender:
                    self.store.save_snapshot(self.account_id, self.email, self.snapshot, conn=contender)
        self.assertIsNone(self.store.load_registration_snapshot(self.account_id, self.email))
        saved = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        self.assertTrue(saved['created'])
