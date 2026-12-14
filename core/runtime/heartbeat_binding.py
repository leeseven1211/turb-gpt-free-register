"""执行进程的持久心跳绑定及恢复通知。"""
from __future__ import annotations

from dataclasses import asdict
from threading import Lock

from .context import RuntimeMode
from .instance_owner import OwnerError


class _HeartbeatBinding:
    """Allocate a durable generation only after the controller acquired owner."""
    def __init__(self, context, owner, bootstrap, collector):
        self.context, self.owner, self.bootstrap = context, owner, bootstrap
        self.collector = collector
        self.reporter = None
        self.generation = None
        self._pause_epoch = 0
        self._epoch_lock = Lock()
        self._settlement_refresh_pending = False

    def owner_pause_changed(self):
        with self._epoch_lock:
            self._pause_epoch += 1
        if self.reporter is not None:
            self.reporter.request_refresh()

    def _settlement_unblocked(self):
        with self._epoch_lock:
            self._settlement_refresh_pending = True
        self.reporter.request_refresh()

    def start(self):
        from core.storage import postgres, runtime_workers
        from .worker_heartbeat import WorkerHeartbeat
        self.owner.require_owner()
        identity = asdict(self.owner.status().identity)
        identity.update(mode=self.context.mode.value, release=self.bootstrap.release)
        with postgres.connect() as conn:
            runtime_workers.ensure_tables(conn)
            self.owner.require_owner()
            self.generation = runtime_workers.begin_generation(self.bootstrap.instance_id,
                identity['nonce'], identity, conn=conn)
        def collect():
            with self._epoch_lock:
                epoch = self._pause_epoch
                accelerated = self._settlement_refresh_pending
                self._settlement_refresh_pending = False
            status = {**self.collector(), '_owner_pause_epoch': epoch}
            if accelerated:
                # 每个常规心跳最多补采一次，防止结算反复开关造成连续写入。
                status['_settlement_only_blocked'] = False
            return status

        def write(status):
            self.context.admission.notify_once_when_unblocked('settlement', None)
            observe_recovery = (self.context.mode == RuntimeMode.WORKER
                                and status.get('_settlement_only_blocked') is True
                                and status.get('ready') is False)
            with postgres.connect() as conn:
                # Pool checkout can outlive an ownership pause. Recheck here,
                # then use the same single writer and generation CAS as usual.
                try:
                    self.owner.require_owner()
                except OwnerError as exc:
                    if exc.code != 'owner_probe_paused':
                        raise
                    status = {**status, 'ready': False}
                    observe_recovery = False
                with self._epoch_lock:
                    if status.get('_owner_pause_epoch') != self._pause_epoch:
                        status = {**status, 'ready': False}
                        observe_recovery = False
                accepted = runtime_workers.heartbeat(self.generation, status, conn=conn)
            if accepted and observe_recovery:
                # 事务提交后订阅。即使采样与提交之间已放行，也能及时补发。
                self.context.admission.notify_once_when_unblocked('settlement', self._settlement_unblocked)
            return accepted
        self.reporter = WorkerHeartbeat(admission=self.context.admission,
            write_heartbeat=write, collect_status=collect)
        self.reporter.start()

    def stop(self, timeout=3.0):
        stopped = self.reporter is None or self.reporter.stop(timeout=timeout)
        self.context.admission.notify_once_when_unblocked('settlement', None)
        return stopped

    def status(self):
        return {'healthy': False, 'state': 'new'} if self.reporter is None else self.reporter.status()
