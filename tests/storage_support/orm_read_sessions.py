"""只读适配器的底层语句与 autocommit 观测。"""
from sqlalchemy import literal, select, text, update

from core.storage import postgres, records
from core.storage.orm.record_entities import AccountIdentity
from core.storage.orm.session import orm_read_session, orm_session
from core.storage.record_tables import ACCOUNTS
from tests.storage_support.orm_rows import query_count


def assert_autocommit_read_and_rejections(test):
    row_id = records.insert_row(ACCOUNTS, {'email': 'synthetic-read@invalid.example'})
    with postgres.connect(autocommit=True) as connection:
        # 首次方言初始化不属于实体操作的热路径。
        with orm_read_session(connection):
            pass
        with query_count() as queries, orm_read_session(connection) as reader:
            test.assertEqual(reader.scalar(select(AccountIdentity.email).where(
                AccountIdentity.id == row_id)), 'synthetic-read@invalid.example')
            for statement in (
                update(AccountIdentity).values(email='forbidden@invalid.example'),
                select(literal(1)), text('SELECT 1'),
                select(AccountIdentity).with_for_update(),
                select(AccountIdentity).where(AccountIdentity.id.in_(
                    select(AccountIdentity.id).with_for_update())),
                select(AccountIdentity).add_cte(select(AccountIdentity.id).with_for_update().cte('locked')),
                select(AccountIdentity).where(text('1=1')),
                select(AccountIdentity).add_cte(update(AccountIdentity).values(
                    email='forbidden@invalid.example').cte('forbidden')),
            ):
                with test.assertRaises(ValueError):
                    reader.execute(statement)
            for capability in ('flush', 'commit', 'rollback', 'connection', 'add', 'delete', 'get'):
                test.assertFalse(hasattr(reader, capability))
        test.assertEqual(queries.count, 1)
        test.assertTrue(connection.autocommit)
        test.assertEqual(connection.info.transaction_status.name, 'IDLE')
        with test.assertRaises(ValueError), orm_session(connection):
            pass
    test.assertEqual(records.get_row(ACCOUNTS, row_id)['email'], 'synthetic-read@invalid.example')
