"""用真实子进程验证 CI runner 的参数边界与退出码。"""

import json
import os

import pytest

from tests.tools.ci_fixtures import capture_tool, runner, subprocess_environment, write


@pytest.mark.parametrize("suite", ["python", "frontend"])
@pytest.mark.parametrize("targets", [[], ["missing/test_absent.py"], ["empty"], ["notes.txt"], ["../outside"]])
def test_runner_rejects_empty_missing_non_test_and_outside_targets(tmp_path, suite, targets):
    root = tmp_path / "repo"
    root.mkdir()
    write(root, "empty/.keep")
    write(root, "notes.txt")
    env = subprocess_environment(root)
    capture_tool(root, "tools/test_isolated.py")
    result = runner(root, suite, targets, env=env)
    assert result.returncode != 0
    assert "can't open file" not in result.stderr, "必须由runner校验拒绝目标"
    assert not (root / "captured.json").exists()


def test_python_runner_passes_json_arguments_without_shell_and_keeps_all_profile(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    target = "tests/test_spaced ; touch INJECTED.py"
    write(root, target, "def test_one():\n    pass\n")
    capture_tool(root, "tools/test_isolated.py")
    result = runner(root, "python", [target], env=subprocess_environment(root))
    assert result.returncode == 0, result.stderr
    assert json.loads((root / "captured.json").read_text()) == ["--profile", "all", "--", target, "-q"]
    assert not (root / "INJECTED.py").exists()


def test_frontend_runner_passes_relative_targets_to_npm_without_shell(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    target = "src/test_spaced ; touch INJECTED.test.ts"
    write(root, f"frontend/{target}", "test('fixture', () => {});\n")
    capture_tool(root, "bin/npm", executable=True)
    env = subprocess_environment(root)
    env["PATH"] = str(root / "bin") + os.pathsep + env["PATH"]
    result = runner(root, "frontend", [target], env=env)
    assert result.returncode == 0, result.stderr
    assert json.loads((root / "captured.json").read_text()) == ["--prefix", "frontend", "test", "--", target]
    assert not (root / "INJECTED.test.ts").exists()


@pytest.mark.parametrize("suite", ["python", "frontend"])
def test_test_tool_failure_exit_code_is_returned_unchanged(tmp_path, suite):
    root = tmp_path / "repo"
    root.mkdir()
    env = subprocess_environment(root)
    if suite == "python":
        target = "tests/test_one.py"
        write(root, target, "def test_one():\n    pass\n")
        capture_tool(root, "tools/test_isolated.py", returncode=7)
    else:
        target = "src/one.test.ts"
        write(root, f"frontend/{target}", "test('fixture', () => {});\n")
        capture_tool(root, "bin/npm", returncode=7, executable=True)
        env["PATH"] = str(root / "bin") + os.pathsep + env["PATH"]
    result = runner(root, suite, [target], env=env)
    assert result.returncode == 7, result.stderr
    assert (root / "captured.json").exists()
