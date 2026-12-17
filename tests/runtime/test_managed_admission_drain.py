"""停止认领后先移交批量准入责任，随后才允许结算和物理关闭。"""
from types import SimpleNamespace

from core.runtime.context import AdmissionGate
from core.runtime.managed import ManagedRuntime


def make_runtime(resolve):
    events = []
    controller = SimpleNamespace(
        context=SimpleNamespace(executes=True, admission=AdmissionGate()), start=lambda: None,
        stop_selected=lambda names, budget: events.append(tuple(names)) or True,
        stop=lambda **kwargs: events.append("components") or True,
        close_owner=lambda **kwargs: events.append("owner-close") or True,
    )
    carrier = SimpleNamespace(
        begin_shutdown=lambda deadline: events.append("begin") or True,
        end_shutdown=lambda deadline: events.append("resume-background") or True,
        drain_runtime=lambda deadline: events.append("settlement-drain") or True,
        stop_runtime=lambda deadline: events.append("settlement-stop") or True,
    )
    runtime = ManagedRuntime(
        controller=controller, heartbeat=SimpleNamespace(start=lambda: None, stop=lambda **kwargs: True),
        producer_names=("producer",), claim_names=("claimer",),
        active_counts=lambda: {"active": 0}, flush=lambda budget: events.append("flush") or True,
        close_executors=lambda budget: events.append("executor-close") or True,
        close_connections=lambda budget: events.append("pool-close") or True,
        close_releases=lambda deadline: events.append("release-close") or True,
        drain_admissions=lambda deadline: resolve(events, deadline), settlement=carrier,
    )
    return runtime, events


def test_admission_recovery_receives_original_deadline_before_first_settlement_drain():
    deadlines = []

    def resolve(events, deadline):
        deadlines.append(deadline)
        events.append("admission-recovery")
        return True

    runtime, events = make_runtime(resolve)
    runtime.start()
    deadline = runtime.stop_deadline(1)
    assert runtime.stop(20)
    assert deadlines == [deadline]
    assert events.index(("claimer",)) < events.index("admission-recovery")
    assert events.index("admission-recovery") < events.index("settlement-drain")
    assert events.index("settlement-stop") < events.index("pool-close") < events.index("owner-close")


def test_unproved_admission_keeps_owner_and_connections_open_for_later_finalization():
    runtime, events = make_runtime(lambda events, deadline: events.append("unproved") or False)
    runtime.start()
    assert not runtime.stop(1)
    assert runtime.status() == {"state": "stop_incomplete", "error_code": "runtime_admission_recovery_pending"}
    assert "settlement-drain" not in events
    assert "pool-close" not in events and "owner-close" not in events
    assert "resume-background" in events
