"""Team 的事务能力不能向业务层传出连接或通用 SQL 执行器。"""
from contextlib import contextmanager
from unittest.mock import Mock, patch


def test_write_scope_only_exposes_named_domain_methods():
    from core.storage.teams import repository
    db = Mock()
    @contextmanager
    def transaction():
        yield db
    with patch.object(repository, 'transaction', transaction):
        with repository.write_scope() as unit:
            for forbidden in ('execute', 'cursor', 'transaction', 'connection', 'call'):
                assert not hasattr(unit, forbidden)
            with patch.object(repository, 'get_team', return_value={'id': 1}) as read:
                assert unit.get_team(1) == {'id': 1}
                read.assert_called_once_with(1, conn=db)


def test_snapshot_sets_isolation_before_any_domain_query():
    from core.storage.teams import repository
    from core.storage.teams import snapshots
    db = Mock()
    @contextmanager
    def connect(**kwargs):
        yield db
    with patch.object(snapshots.postgres, 'connect', connect):
        with snapshots.read_snapshot() as unit:
            db.execute.assert_called_once_with('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            with patch.object(repository, 'get_team', return_value={'id': 1}):
                assert unit.get_team(1) == {'id': 1}
            assert not hasattr(unit, 'execute')
            assert not hasattr(unit, 'create_probe')


def test_task_factory_receives_limited_unit_and_same_transaction():
    from core.storage.teams import repository, request_outbox
    db = Mock()
    captured = []
    def factory(unit, kind, payload):
        captured.append(unit)
        assert not hasattr(unit, 'cursor')
        with patch.object(repository, 'get_team', return_value={'id': 9}) as read:
            unit.get_team(9)
            read.assert_called_once_with(9, conn=db)
        return {'task_id': 3, 'run_id': 4}
    with patch.object(repository, 'enqueue_outbox', return_value={'id': 5}) as outbox:
        refs, _ = request_outbox._task_and_outbox(db, 'team_sync', 'team', 9, {}, task_factory=factory)
    assert refs == {'task_id': 3, 'run_id': 4}
    assert outbox.call_args.kwargs['conn'] is db
    import pytest
    with pytest.raises(RuntimeError, match='事务范围'):
        captured[0].get_team(9)


def test_notification_subscription_preserves_lifecycle_without_connection_methods():
    from core.storage.teams.notifications import TeamSubscription, wait_for_change
    db = Mock(closed=False)
    db.notifies.return_value = (value for value in [object()])
    with TeamSubscription(db) as subscription:
        assert not hasattr(subscription, 'execute')
        assert not hasattr(subscription, 'cursor')
        assert subscription.closed is False
        assert wait_for_change(subscription, timeout=.1) is True
    db.close.assert_called_once_with()


def test_work_unit_cannot_be_reused_after_transaction_scope():
    from core.storage.teams import repository
    db = Mock()
    @contextmanager
    def transaction():
        yield db
    with patch.object(repository, 'transaction', transaction):
        with repository.write_scope() as unit:
            pass
    import pytest
    with patch.object(repository, 'get_team') as read:
        with pytest.raises(RuntimeError, match='事务范围'):
            unit.get_team(1)
        read.assert_not_called()
