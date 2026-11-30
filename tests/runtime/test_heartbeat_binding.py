from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.runtime.assembly import _HeartbeatBinding
from core.runtime.context import RuntimeContext
from core.runtime.instance_owner import OwnerError, OwnerIdentity
from core.runtime import worker_heartbeat
from core.storage import postgres, runtime_workers


def test_heartbeat_waiting_for_pool_cannot_publish_preresume_readiness(monkeypatch):
    owner = SimpleNamespace(paused=False)
    owner.status = lambda: SimpleNamespace(identity=OwnerIdentity('host', 1, 'start', 'nonce'))

    def require_owner():
        if owner.paused:
            raise OwnerError('owner_probe_paused')

    owner.require_owner = require_owner
    context = RuntimeContext('worker')
    bootstrap = SimpleNamespace(release='test', instance_id='test')
    binding = _HeartbeatBinding(context, owner, bootstrap, lambda: {'ready': True})
    borrower = SimpleNamespace(count=0)
    connection = object()
    history = []

    @contextmanager
    def connect():
        borrower.count += 1
        if borrower.count == 2:
            owner.paused = True
            binding.owner_pause_changed()
            owner.paused = False
            binding.owner_pause_changed()
        yield connection

    class Reporter:
        def __init__(self, *, admission, write_heartbeat, collect_status):
            self.collect = collect_status
            self.write = write_heartbeat
            self.wakes = 0

        def start(self):
            pass

        def request_refresh(self):
            self.wakes += 1

    def heartbeat(generation, status, *, conn=None):
        # Mirror lazy pool checkout when the caller did not supply a connection.
        if conn is None:
            with postgres.connect() as current:
                return heartbeat(generation, status, conn=current)
        assert conn is connection
        history.append((generation, status['ready']))
        return True

    monkeypatch.setattr(postgres, 'connect', connect)
    monkeypatch.setattr(runtime_workers, 'ensure_tables', lambda conn: None)
    monkeypatch.setattr(runtime_workers, 'begin_generation', lambda *a, **kw: 'generation')
    monkeypatch.setattr(runtime_workers, 'heartbeat', heartbeat)
    monkeypatch.setattr(worker_heartbeat, 'WorkerHeartbeat', Reporter)
    binding.start()
    reporter = binding.reporter
    assert reporter.write(reporter.collect())
    assert reporter.write(reporter.collect())
    assert history == [('generation', False), ('generation', True)]
    assert reporter.wakes == 2


def test_settlement_recovery_wakes_only_published_single_block(monkeypatch):
    context = RuntimeContext('worker')
    gate = context.admission
    gate.unblock('startup')
    owner = Mock()
    owner.status.return_value.identity = OwnerIdentity('host', 1, 'start', 'nonce')
    blocked = {'ready': False, '_settlement_only_blocked': True}
    binding = _HeartbeatBinding(context, owner, SimpleNamespace(release='test', instance_id='test'),
                                lambda: dict(blocked))
    reporter = Mock()

    def create_reporter(**kwargs):
        reporter.collect = kwargs['collect_status']
        reporter.write = kwargs['write_heartbeat']
        return reporter

    transaction = SimpleNamespace(active=False, fail_commit=False)

    @contextmanager
    def connect():
        transaction.active = True
        try:
            yield object()
            if transaction.fail_commit:
                raise OSError('commit_failed')
        finally:
            transaction.active = False

    def on_refresh():
        assert not transaction.active

    reporter.request_refresh.side_effect = on_refresh

    monkeypatch.setattr(postgres, 'connect', connect)
    monkeypatch.setattr(runtime_workers, 'ensure_tables', lambda _conn: None)
    monkeypatch.setattr(runtime_workers, 'begin_generation', Mock(return_value='generation'))
    write = Mock(return_value=True)
    monkeypatch.setattr(runtime_workers, 'heartbeat', write)
    monkeypatch.setattr(worker_heartbeat, 'WorkerHeartbeat', create_reporter)
    binding.start()

    # 没有发布过阻塞心跳时，频繁开关门禁不会产生额外心跳。
    gate.block('settlement')
    gate.unblock('settlement')
    reporter.request_refresh.assert_not_called()

    # 连续发布阻塞采样，解除只唤醒一次。
    gate.block('settlement')
    assert reporter.write(reporter.collect())
    assert reporter.write(reporter.collect())
    reporter.request_refresh.assert_not_called()
    gate.unblock('settlement')
    gate.unblock('settlement')
    assert reporter.request_refresh.call_count == 1

    # 加速采样遇到新一轮结算且写入前已解除，也不能连续即时续写。
    gate.block('settlement')
    sampled = reporter.collect()
    gate.unblock('settlement')
    assert reporter.write(sampled)
    assert reporter.request_refresh.call_count == 1

    # 正常周期中，采样和提交之间解除应在提交后补发。
    gate.block('settlement')
    sampled = reporter.collect()
    gate.unblock('settlement')
    assert reporter.write(sampled)
    assert reporter.request_refresh.call_count == 2

    # 混合故障或被新一代 Worker 拒绝的心跳不能登记通知。
    assert reporter.write(reporter.collect())
    blocked['_settlement_only_blocked'] = False
    gate.block('settlement')
    assert reporter.write(reporter.collect())
    gate.unblock('settlement')
    blocked['_settlement_only_blocked'] = True
    gate.block('settlement')
    write.return_value = False
    assert reporter.write(reporter.collect()) is False
    gate.unblock('settlement')
    assert reporter.request_refresh.call_count == 2

    # 已登记后若下一次心跳提交失败，旧订阅不可继续触发。
    write.return_value = True
    gate.block('settlement')
    assert reporter.write(reporter.collect())
    transaction.fail_commit = True
    with pytest.raises(OSError):
        reporter.write(reporter.collect())
    gate.unblock('settlement')
    assert reporter.request_refresh.call_count == 2
    transaction.fail_commit = False

    # 采样后所有权变化，由已有所有权通知唤醒，结算解除不重复通知。
    gate.block('settlement')
    sampled = reporter.collect()
    binding.owner_pause_changed()
    assert reporter.write(sampled)
    gate.unblock('settlement')
    assert reporter.request_refresh.call_count == 3

    # 停止后解除门禁不再唤醒旧的心跳线程。
    gate.block('settlement')
    assert reporter.write(reporter.collect())
    reporter.stop.return_value = True
    assert binding.stop()
    gate.unblock('settlement')
    assert reporter.request_refresh.call_count == 3

    # 停止超时后，先前滞后的提交仍可能完成。最终心跳也要撤销该订阅。
    gate.block('settlement')
    sampled = reporter.collect()
    reporter.stop.return_value = False
    assert not binding.stop()
    assert reporter.write(sampled)
    assert reporter.write({'state': 'stopping', 'ready': False})
    gate.unblock('settlement')
    assert reporter.request_refresh.call_count == 3
