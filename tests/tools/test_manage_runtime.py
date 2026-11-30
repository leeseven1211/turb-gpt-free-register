"""验证角色控制命令与并发状态查询的锁边界。"""

import json

import pytest

from tools import manage_runtime


@pytest.fixture
def runtime_dir(tmp_path, monkeypatch):
    directory = tmp_path / "runtime"
    monkeypatch.setenv("TURB_RUNTIME_DIR", str(directory))
    monkeypatch.setenv("TURB_INSTANCE_ID", "launcher-test")
    return directory


@pytest.mark.parametrize("command", ["status", "check", "ready"])
def test_query_reports_both_roles_while_controller_holds_lock(command, runtime_dir, capsys):
    with manage_runtime.control_lock(runtime_dir):
        assert manage_runtime.main([command, "all"]) == 1

    output = capsys.readouterr()
    statuses = [json.loads(line) for line in output.out.splitlines()]
    assert [(row["role"], row["state"]) for row in statuses] == [
        ("web", "absent"), ("worker", "absent"),
    ]
    assert output.err == ""


@pytest.mark.parametrize("command", ["start", "stop", "restart"])
def test_control_commands_still_require_exclusive_lock(command, runtime_dir, monkeypatch, capsys):
    def unexpected_control(*args, **kwargs):
        pytest.fail("持锁期间不应执行角色控制")

    monkeypatch.setattr(manage_runtime.RoleManager, command, unexpected_control)
    with manage_runtime.control_lock(runtime_dir):
        assert manage_runtime.main([command, "web"]) == 3

    assert json.loads(capsys.readouterr().err)["error_code"] == "launcher_busy"
