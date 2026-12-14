"""注册 ORM 验证的合成事实与独立数据库断言。"""
from core.storage import postgres, registration
from tests.storage_support.orm_rows import mapped_operations, query_count


def initialize():
    registration.reset_ready()
    registration.init()


def set_private(attempt_id):
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"UPDATE {postgres.qualified('registration_attempts')} "
                       "SET private_context=%s::jsonb WHERE id=%s",
                       ('{"password":"synthetic-private"}', attempt_id))


def assert_attempt_exists(test, attempt_id, *, present=True):
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"SELECT id FROM {postgres.qualified('registration_attempts')} WHERE id=%s", (attempt_id,))
        test.assertEqual(cursor.fetchone() is not None, present)


def rollback_attempt_link(test, job_id):
    """外层事务回滚必须同时回滚 ORM 事实及旧 Job 关联。"""
    from core.storage import records
    saved = None
    try:
        with records.transaction() as connection:
            saved = registration.ensure_attempt_for_job(job_id, conn=connection)
            raise RuntimeError('synthetic rollback')
    except RuntimeError:
        pass
    assert_attempt_exists(test, saved['id'], present=False)
    test.assertIsNone(records.get_row(records.JOBS, job_id)['attempt_id'])


def create_job():
    from core.storage import records
    return records.insert_row(records.JOBS, {'job_uuid': 'synthetic-link', 'email': 'rollback@invalid.example',
                                            'status': 'pending', 'job_type': 'registration'})


def assert_legacy_attempt_mapping(test):
    from core.storage.orm.base import Base
    from core.storage.orm.operation_entities import RegistrationAttempt
    from core.storage.orm.registration_entities import RegistrationFact
    test.assertIs(RegistrationFact.registry, Base.registry)
    test.assertNotIn('private_context', RegistrationAttempt.__table__.columns)
    test.assertNotIn('root_job_id', RegistrationAttempt.__table__.columns)
    test.assertIn('private_context', RegistrationFact.__table__.columns)


def seed_retry_candidates():
    from core.storage import records
    def job(name, retry, **values):
        return records.insert_row(records.JOBS, {'job_uuid': name, 'email': name + '@invalid.example',
            'status': 'failed', 'job_type': 'registration', 'retry_attempt': retry, **values})
    allowed = job('candidate', 1)
    job('exhausted', 9)
    parent = job('parent', 1)
    job('child', 9, parent_job_id=parent)
    return allowed


def active_registration_sources():
    from core.storage import records
    from core.storage.registration import operation_sources
    records.insert_row(records.JOBS, {'job_uuid': 'legacy-active', 'email': ' LEGACY@invalid.example ',
        'status': 'running', 'job_type': None, 'account_id': 101})
    records.insert_row(records.JOBS, {'job_uuid': 'codex-active', 'email': 'codex@invalid.example',
        'status': 'running', 'job_type': 'codex_retry', 'account_id': 102})
    with postgres.connect() as connection:
        return operation_sources.active_completion_registration(connection, [101, 102], [])
