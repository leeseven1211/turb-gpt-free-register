"""终态聚合的独立内存责任及真实调用线程；禁止访问数据库。"""
from threading import Barrier, Lock, RLock, Thread
from time import monotonic, sleep
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations.settlement_contracts import SettlementIntent
from tests.operations.settlement_coordinator_support import domain_for


def receipt(intent):
    return {'transition_id': intent.transition_id, 'request_digest': intent.request_digest,
            'actual_result': {'status': 'success'}, 'run_id': intent.origin['run_id']}


def wait_until(predicate, timeout=2):
    deadline = monotonic() + timeout
    while not predicate() and monotonic() < deadline:
        sleep(.001)
    assert predicate()


def require_pair(env, monkeypatch, *, every_group=False):
    """只在测试里等兼容 runnable 成对到达，不改变生产收集窗口。"""
    original, opened = env.queue._choose, set()
    def choose(owner, state, key, lane, request):
        if getattr(request, 'scalar_only', False):
            return original(owner, state, key, lane, request)
        if every_group or key not in opened:
            deadline = monotonic() + 2
            with state.condition:
                while True:
                    used = env.queue._used_actors(lane)
                    candidates = [other for other in lane.queued if other is not request
                                  and not getattr(other, 'scalar_only', False)
                                  and env.queue._runnable(other, used, monotonic(), None)]
                    if any(all(left != right for left, right in zip(request.submit.actors(), other.submit.actors()))
                           for other in candidates):
                        break
                    remaining = deadline - monotonic()
                    assert remaining > 0, '测试用的第二个兼容候选未到达'
                    state.condition.wait(min(.01, remaining))
                opened.add(key)
        return original(owner, state, key, lane, request)
    monkeypatch.setattr(env.queue, '_choose', choose)


class Calls:
    def __init__(self):
        self.lock, self.results, self.errors = Lock(), {}, {}
        self.threads = []

    def start(self, queue, owner, items, *, deadlines=None, synchronized=True):
        barrier = Barrier(len(items)) if synchronized and len(items) > 1 else None
        for offset, item in enumerate(items):
            deadline = deadlines[offset] if deadlines is not None else monotonic() + 3

            def run(item=item, deadline=deadline):
                try:
                    if barrier:
                        barrier.wait(2)
                    result = queue.submit(owner, item, deadline=deadline)
                    with self.lock:
                        self.results[item.intent.transition_id] = result
                except BaseException as error:
                    with self.lock:
                        self.errors[item.intent.transition_id] = error

            thread = Thread(target=run, name=f'terminal-test-{len(self.threads)}')
            self.threads.append(thread)
            thread.start()
        return self

    def join(self):
        for thread in self.threads:
            thread.join(3)
            assert not thread.is_alive(), '终态调用线程仍未退出'
        return self


@pytest.fixture
def batch_queue(monkeypatch):
    from core.operations import terminal_submit_batch as queue
    from core.operations.native_terminal_submit import NativeTerminalSubmit
    from core.storage import postgres
    from core.storage.operations import settlements

    owner = SimpleNamespace(_LOCK=RLock(), _STOP=False, _DEADLINE=None, _REGISTRY={}, _EXPECTED=set())
    owner._key = lambda execution, ticket=None: (
        execution.settlement_domain.domain_id, execution.permit_id, execution.execution_id)
    storage = Mock(side_effect=lambda intents, **kwargs: tuple({'receipt': receipt(intent)} for intent in intents))
    scalar = Mock(side_effect=lambda intent, **kwargs: receipt(intent))
    monkeypatch.setattr(settlements, 'submit_managed_terminals', storage, raising=False)
    monkeypatch.setattr(settlements, 'submit_intent', scalar)
    monkeypatch.setattr(postgres, 'connect', Mock(side_effect=AssertionError('聚合离线测试禁止数据库连接')))

    def make(index, *, batch=10, account=None, target=None, domain=None, changes=None, payload=None):
        domain = domain or domain_for('terminal_queue')
        run = {'id': index, 'run_uuid': f'run-{index}', 'task_id': index + 100,
               'task_uuid': f'task-{index}', 'account_id': account or index + 1000, 'batch_id': batch,
               'source_system': 'native_operations', 'task_type': 'plan_check',
               'resource_family': 'openai_interactive', 'parent_task_id': None,
               'data': {'bulk_target_round_id': target or index + 2000}}
        run.update(changes or {})
        ticket = {'version': 1, 'ticket_id': f'ticket-{index}', 'domain_id': domain.domain_id,
                  'operation_schema': domain.operation_schema, 'permit_schema': domain.permit_schema,
                  'permit_id': f'permit-{index}', 'execution_id': f'execution-{index}',
                  'execution_key': f'operation_run:{index}', 'run_id': index, 'run_uuid': f'run-{index}',
                  'task_id': index + 100, 'task_uuid': f'task-{index}', 'owner': {}}
        execution = SimpleNamespace(claimed_run=run, settlement_ticket=ticket, settlement_domain=domain,
                                    permit_id=ticket['permit_id'], execution_id=ticket['execution_id'])
        submit = NativeTerminalSubmit.for_execution(execution, domain=domain)
        origin = {**ticket, 'lease_requirement': 'final', 'lease_token': f'lease-{index}'}
        intent = SettlementIntent(f'transition-{index}', 'terminal', origin,
                                  payload or {'status': 'success'}, (), '')
        item = SimpleNamespace(intent=intent, _submit=submit, inflight=True, execution=execution, ticket=ticket)
        key = owner._key(execution)
        owner._REGISTRY[key] = item
        owner._EXPECTED.add(key)
        return item

    yield SimpleNamespace(queue=queue, owner=owner, make=make, storage=storage, scalar=scalar,
                          native=NativeTerminalSubmit)
    assert queue.runtime_counts(owner) == {'queued': 0, 'inflight': 0, 'leaders': 0}
