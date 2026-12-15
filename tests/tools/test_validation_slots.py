"""用独立的无数据库进程验证共享名额、排队与退出。"""
from contextlib import contextmanager
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

import pytest


pytestmark = pytest.mark.skipif(os.name != "posix", reason="本机调度要求文件锁")
ROOT = Path(__file__).resolve().parents[2]
PROGRAM = """
from tools.local_validation.slots import reserve, run_child
import os, sys, time
from pathlib import Path
kind, port, control = sys.argv[1:]
control = Path(control)
with reserve(kind, port=int(port)) as lease:
    control.touch()
    if os.environ.get('SPAWN_CHILD'):
        code = '''import os, sys, time
from pathlib import Path
marker = Path(sys.argv[1])
marker.with_suffix(".pid").write_text(str(os.getpid()))
while not marker.with_suffix(".done").exists():
    time.sleep(0.02)
marker.with_suffix(".exited").touch()
'''
        result = run_child([sys.executable, "-c", code, str(control)],
                           Path.cwd(), dict(os.environ), lease)
        sys.exit(result)
    while not control.with_suffix(".done").exists():
        time.sleep(0.02)
"""


def wait_for(predicate):
    until = time.monotonic() + 8
    while not predicate():
        assert time.monotonic() < until, "等待调度事件超时"
        time.sleep(0.02)


@pytest.fixture
def jobs(tmp_path):
    spawned = []

    @contextmanager
    def start(kind, *, port=55432, queued=False, child=False):
        work = tmp_path / f"work-{len(spawned)}"
        work.mkdir()
        marker = work / "ready"
        env = dict(os.environ, PYTHONPATH=str(ROOT), HOME=str(tmp_path), SPAWN_CHILD="1" if child else "")
        env.pop("TURB_VALIDATION_PARENT", None)
        proc = subprocess.Popen([sys.executable, "-c", PROGRAM, kind, str(port), str(marker)], cwd=work, env=env)
        spawned.append(proc)
        try:
            if queued:
                wait_for(lambda: marker.exists() or any(
                    (tmp_path / ".turb-validation-locks").glob(f"{port}-wait-*")
                ))
                time.sleep(0.12)
                assert proc.poll() is None and not marker.exists()
            else:
                wait_for(marker.exists)
            yield proc, marker
        finally:
            marker.with_suffix(".done").touch()
            if proc.poll() is None and not marker.exists():
                proc.terminate()
            proc.wait(timeout=8)
    return start


@pytest.mark.parametrize("kinds", [("normal", "normal", "normal"), ("heavy", "heavy")])
def test_capacity_across_worktrees(jobs, kinds):
    from contextlib import ExitStack
    with ExitStack() as stack:
        live = [stack.enter_context(jobs(k)) for k in kinds]
        with jobs(kinds[0], queued=True) as (_, next_job):
            if len(kinds) == 2:
                # 同一实例中排在队首的重测不能占着半个名额。
                assert all(process.poll() is None for process, _ in live)
            live[0][1].with_suffix(".done").touch()
            wait_for(next_job.exists)


def test_exclusive_waiter_precedes_later_normal_and_other_port_is_free(jobs):
    with jobs("normal") as (_, live), jobs("exclusive", queued=True) as (_, writer):
        with jobs("normal", queued=True) as (_, last), jobs("exclusive", port=55433):
            live.with_suffix(".done").touch()
            wait_for(writer.exists)
            assert not last.exists()
            writer.with_suffix(".done").touch()
            wait_for(last.exists)


def test_dead_waiter_and_crashed_owner_are_reclaimed(jobs):
    with jobs("exclusive") as (owner, _), jobs("exclusive", queued=True) as (first, _):
        first.kill()
        first.wait(timeout=5)
        with jobs("normal", queued=True) as (_, second):
            owner.kill()
            owner.wait(timeout=5)
            wait_for(second.exists)


def test_child_retains_locks_when_parent_dies(jobs):
    with jobs("exclusive", child=True) as (parent, marker):
        wait_for(marker.with_suffix(".pid").exists)
        parent.kill()
        parent.wait(timeout=5)
        with jobs("normal", queued=True) as (_, next_job):
            marker.with_suffix(".done").touch()
            wait_for(marker.with_suffix(".exited").exists)
            wait_for(next_job.exists)


def test_termination_reaps_child_before_releasing(jobs):
    with jobs("exclusive", child=True) as (parent, marker):
        pid_file = marker.with_suffix(".pid")
        wait_for(lambda: pid_file.exists() and pid_file.stat().st_size)
        child = int(pid_file.read_text())
        parent.send_signal(signal.SIGTERM)
        assert parent.wait(timeout=8) != 0
        with pytest.raises(ProcessLookupError):
            os.kill(child, 0)
        with jobs("normal"):
            pass


def test_mixed_capacity_and_cancelled_waiter(jobs):
    with jobs("heavy"), jobs("heavy"), jobs("normal") as (_, third):
        with jobs("normal", queued=True) as (waiting, _):
            waiting.terminate()
            waiting.wait(timeout=5)
        with jobs("normal", queued=True) as (_, next_job):
            third.with_suffix(".done").touch()
            wait_for(next_job.exists)


def test_refuses_shared_directory(tmp_path, monkeypatch):
    from tools.local_validation.slots import reserve, ScheduleError

    monkeypatch.setenv("HOME", str(tmp_path))
    directory = tmp_path / ".turb-validation-locks"
    directory.mkdir()
    directory.chmod(0o777)
    with pytest.raises(ScheduleError), reserve("normal"):
        pytest.fail("不应使用非私有目录")


def test_cancellation_waits_for_remaining_group_members(tmp_path):
    from tools.local_validation.slots import Reservation, run_child

    # 组长立即退出，子进程不继承描述符，用额外时间完成收尾。
    finished = tmp_path / "finished"
    member = """
import os, signal, sys, time
from pathlib import Path
signal.signal(signal.SIGTERM, signal.SIG_IGN)
os.kill(int(sys.argv[1]), signal.SIGTERM)
time.sleep(0.5)
Path(sys.argv[2]).touch()
"""
    leader = """
import subprocess, sys, time
subprocess.Popen([sys.executable, '-c', *sys.argv[1:]], close_fds=True)
time.sleep(8)
"""
    result = run_child(
        [sys.executable, "-c", leader, member, str(os.getpid()), str(finished)],
        tmp_path, dict(os.environ), Reservation(),
    )
    assert result == 128 + signal.SIGTERM
    assert finished.exists()
