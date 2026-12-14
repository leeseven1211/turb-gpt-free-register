"""设备快照试点的查询次数、旧表和跨 schema 行为。"""
import os
from unittest.mock import patch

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
