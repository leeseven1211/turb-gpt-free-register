"""执行 CI 的边界脚本，验证选测接线、安全传参与最终状态。"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/ci.yml"


def job_source(name: str) -> str:
    source = WORKFLOW.read_text(encoding="utf-8")
    match = re.search(rf"^  {re.escape(name)}:\n(.*?)(?=^  [\w-]+:|\Z)", source, re.M | re.S)
    assert match, f"缺少 CI 作业：{name}"
    return match.group(1)


def step_script(job: str, step_id: str) -> str:
    source = job_source(job)
    step = re.search(rf"^      - id: {step_id}\n(.*?)(?=^      - |\Z)", source, re.M | re.S)
    assert step, f"缺少 CI 边界步骤：{job}/{step_id}"
    body = re.search(r"^        run: \|\n(.*)", step.group(1), re.M | re.S)
    assert body, f"CI 边界步骤需要独立脚本：{job}/{step_id}"
    return textwrap.dedent(body.group(1))


def run_script(script: str, root: Path, **environment: str) -> subprocess.CompletedProcess:
    env = {"PATH": str(Path(sys.executable).parent) + os.pathsep + os.defpath}
    env.update(environment)
    return subprocess.run(
        ["bash", "-e", "-o", "pipefail", "-c", script],
        cwd=root, env=env, capture_output=True, text=True, check=False,
    )


def command_capture(root: Path, name: str) -> Path:
    path = root / "tools/ci" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "import json, os, pathlib, sys\n"
        "pathlib.Path(os.environ['CAPTURE']).write_text(json.dumps(sys.argv[1:]))\n",
        encoding="utf-8",
    )
    return root / "arguments.json"


class CiWorkflowTests(unittest.TestCase):
    def test_storage_guard_is_unconditional_before_selection_and_uses_trusted_source(self):
        plan = job_source("plan")
        self.assertLess(plan.index("- id: storage"), plan.index("- id: select"))
        step = plan.split("- id: storage", 1)[1].split("- id: select", 1)[0]
        self.assertNotIn("if:", step)
        script = step_script("plan", "storage")
        self.assertNotIn("${{", script)
        self.assertIn('os.environ["DEFAULT_BRANCH"]', script)
        self.assertIn('set(candidate) == {"0"}', script)
        self.assertIn('event == "workflow_dispatch"', script)
        self.assertNotIn("github.sha", step)
        self.assertIn('"git", "show"', script)
        self.assertIn(":tools/ci/run_storage_guard.py", script)
        self.assertIn("github.event.pull_request.base.sha", step)

    def test_manual_dispatch_forces_full_without_inputs_or_shell_interpolation(self):
        """手动入口丢失 --full，或把提交上下文展开为 shell 命令时失败。"""
        source = WORKFLOW.read_text(encoding="utf-8")
        triggers = source.split("\njobs:", 1)[0]
        self.assertRegex(triggers, r"(?m)^  workflow_dispatch:\s*$")
        self.assertNotIn("inputs:", triggers)
        plan = job_source("plan")
        self.assertRegex(plan, r"fetch-depth: 0\b")
        self.assertIn("github.event.pull_request.base.sha", plan)
        self.assertIn("github.event.before", plan)
        self.assertIn("github.event.pull_request.head.sha", plan)
        self.assertIn("github.event_name == 'workflow_dispatch'", plan)
        script = step_script("plan", "select")
        self.assertNotIn("${{", script)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            capture = command_capture(root, "select_tests.py")
            base = "base $(touch injected); with spaces\nand newline"
            for manual in ("false", "true"):
                result = run_script(
                    script, root, BASE_SHA=base, HEAD_SHA="head;$(touch injected)",
                    MANUAL_FULL=manual, GITHUB_OUTPUT=str(root / "output"), CAPTURE=str(capture),
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                arguments = json.loads(capture.read_text())
                self.assertEqual(arguments[arguments.index("--base") + 1], base)
                self.assertEqual(arguments[arguments.index("--head") + 1], "head;$(touch injected)")
                self.assertEqual("--full" in arguments, manual == "true")
                self.assertIn("--event", arguments)
                self.assertEqual(arguments[arguments.index("--event") + 1], "push")
                self.assertIn("--github-output", arguments)
                self.assertIn("--output", arguments)
            self.assertFalse((root / "injected").exists())

    def test_selection_outputs_drive_jobs_and_preserve_isolation(self):
        """输出字段错接或动态矩阵恢复到 shell 路径列表时失败。"""
        plan = job_source("plan")
        for field in ("python_enabled", "frontend_enabled", "docs_enabled", "python_matrix", "frontend_targets"):
            self.assertIn(f"steps.select.outputs.{field}", plan)
        self.assertIn("steps.select.outputs.docs_enabled == 'true'", plan)
        self.assertIn("tools/ci/check_docs.py", plan)
        self.assertIn("docs_checked: ${{ steps.docs.outcome }}", plan)
        self.assertIn("- id: docs", plan)
        python = job_source("postgres-extended")
        self.assertIn("fromJSON(needs.plan.outputs.python_matrix)", python)
        self.assertIn("toJSON(matrix.paths)", python)
        self.assertIn("needs.plan.outputs.python_enabled == 'true'", python)
        self.assertIn("image: postgres:16", python)
        self.assertIn("TURB_DB_SCHEMA: test_ci", python)
        self.assertIn('TURB_ALLOW_PRODUCTION_DB: "0"', python)
        self.assertIn("needs.plan.outputs.frontend_targets", job_source("frontend"))
        self.assertIn("needs.plan.outputs.python_enabled == 'true'", job_source("checks"))

    def test_runner_receives_json_as_one_literal_argument(self):
        """目标 JSON 内的空格、换行和命令替换不得产生额外参数或命令。"""
        targets = json.dumps(["tests/one space.py", "$(touch injected);\nsecond"])
        for job, suite in (("postgres-extended", "python"), ("frontend", "frontend")):
            with self.subTest(suite=suite), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                capture = command_capture(root, "run_tests.py")
                script = step_script(job, "run-tests")
                self.assertNotIn("${{", script)
                result = run_script(script, root, TARGETS=targets, CAPTURE=str(capture))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(capture.read_text()), ["--suite", suite, "--targets", targets])
                self.assertFalse((root / "injected").exists())

    def test_final_test_gate_rejects_failed_plan_and_required_skips(self):
        """上游失败或必需作业被跳过时，稳定的 test 检查必须失败。"""
        source = job_source("test")
        self.assertIn("always()", source)
        for job in ("plan", "checks", "postgres-extended", "frontend"):
            self.assertIn(job, source)
        self.assertIn("toJSON(needs)", source)
        self.assertIn("needs.plan.outputs.python_enabled", source)
        self.assertIn("needs.plan.outputs.frontend_enabled", source)
        for field in ("mode", "docs_enabled", "docs_checked"):
            self.assertIn(f"needs.plan.outputs.{field}", source)
        script = step_script("test", "gate")
        jobs = {name: {"result": "success"} for name in ("plan", "checks", "postgres-extended", "frontend")}
        cases = [(jobs, "true", "true", 0)]
        docs = {name: {"result": "skipped"} for name in jobs}
        docs["plan"] = {"result": "success"}
        cases.append((docs, "false", "false", 0))
        frontend_only = {key: dict(value) for key, value in docs.items()}
        frontend_only["frontend"]["result"] = "success"
        cases.append((frontend_only, "false", "true", 0))
        python_only = {key: dict(value) for key, value in jobs.items()}
        python_only["frontend"]["result"] = "skipped"
        cases.append((python_only, "true", "false", 0))
        unexpected_failure = {key: dict(value) for key, value in docs.items()}
        unexpected_failure["frontend"]["result"] = "failure"
        cases.append((unexpected_failure, "false", "false", 1))
        for name in jobs:
            for status in ("failure", "cancelled", "skipped"):
                changed = {key: dict(value) for key, value in jobs.items()}
                changed[name]["result"] = status
                cases.append((changed, "true", "true", 1))
        cases.append((jobs, "", "true", 1))
        with tempfile.TemporaryDirectory() as directory:
            for states, python, frontend, expected in cases:
                with self.subTest(states=states, python=python):
                    result = run_script(
                        script, Path(directory), NEEDS_JSON=json.dumps(states),
                        PYTHON_ENABLED=python, FRONTEND_ENABLED=frontend,
                        MODE="docs" if python == frontend == "false" else "targeted",
                        DOCS_ENABLED="true" if python == frontend == "false" else "false",
                        DOCS_CHECKED="success" if python == frontend == "false" else "skipped",
                    )
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def test_final_gate_requires_mode_all_flags_and_document_execution_proof(self):
        """文档开关/执行证明丢失、零检查或模式不一致不得通过。"""
        docs_jobs = {name: {"result": "skipped"} for name in ("checks", "postgres-extended", "frontend")}
        docs_jobs["plan"] = {"result": "success"}
        all_jobs = {name: {"result": "success"} for name in docs_jobs}
        base = {
            "MODE": "docs", "PYTHON_ENABLED": "false", "FRONTEND_ENABLED": "false",
            "DOCS_ENABLED": "true", "DOCS_CHECKED": "success",
        }
        cases = [
            ({}, docs_jobs, 0),
            ({"DOCS_ENABLED": ""}, docs_jobs, 1),
            ({"DOCS_ENABLED": "True"}, docs_jobs, 1),
            ({"MODE": ""}, docs_jobs, 1),
            ({"MODE": "unknown"}, docs_jobs, 1),
            ({"MODE": "targeted"}, docs_jobs, 1),
            ({"DOCS_ENABLED": "false", "DOCS_CHECKED": "skipped"}, docs_jobs, 1),
            ({"MODE": "targeted", "DOCS_ENABLED": "false", "DOCS_CHECKED": "skipped"}, docs_jobs, 1),
            ({"MODE": "full"}, all_jobs, 1),
            ({"PYTHON_ENABLED": "true"}, all_jobs, 1),
            ({"FRONTEND_ENABLED": "true"}, all_jobs, 1),
            ({"MODE": "full", "PYTHON_ENABLED": "true", "FRONTEND_ENABLED": "true"}, all_jobs, 0),
        ]
        for outcome in ("", "skipped", "failure", "cancelled"):
            cases.append(({"DOCS_CHECKED": outcome}, docs_jobs, 1))
        for outcome in ("skipped", "success"):
            cases.append(({
                "MODE": "targeted", "PYTHON_ENABLED": "true", "FRONTEND_ENABLED": "true",
                "DOCS_ENABLED": "false", "DOCS_CHECKED": outcome,
            }, all_jobs, 0))
        for outcome in ("", "failure", "cancelled"):
            cases.append(({
                "MODE": "targeted", "PYTHON_ENABLED": "true", "FRONTEND_ENABLED": "true",
                "DOCS_ENABLED": "false", "DOCS_CHECKED": outcome,
            }, all_jobs, 1))
        script = step_script("test", "gate")
        with tempfile.TemporaryDirectory() as directory:
            for overrides, jobs, expected in cases:
                environment = {**base, **overrides, "NEEDS_JSON": json.dumps(jobs)}
                with self.subTest(overrides=overrides):
                    result = run_script(script, Path(directory), **environment)
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def test_checkout_uses_merge_tree_while_diff_keeps_pr_source_identity(self):
        """PR 选测比较来源提交，实际目录与测试必须检出 GitHub 合并树。"""
        for name in ("plan", "checks", "postgres-extended", "frontend"):
            checkout = re.search(
                r"^      - uses: actions/checkout@v4\n(.*?)(?=^      - |\Z)",
                job_source(name), re.M | re.S,
            )
            self.assertIsNotNone(checkout)
            self.assertIn("ref: ${{ github.sha }}", checkout.group(1))
            self.assertNotIn("github.event.pull_request.head.sha", checkout.group(1))
        plan = job_source("plan")
        self.assertIn("BASE_SHA: ${{ github.event.pull_request.base.sha || github.event.before }}", plan)
        self.assertIn("HEAD_SHA: ${{ github.event.pull_request.head.sha || github.sha }}", plan)
        self.assertIn("EVENT_NAME: ${{ github.event_name }}", plan)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            capture = command_capture(root, "select_tests.py")
            result = run_script(
                step_script("plan", "select"), root, BASE_SHA="base", HEAD_SHA="source-head",
                EVENT_NAME="pull_request", MANUAL_FULL="false", GITHUB_OUTPUT=str(root / "output"),
                CAPTURE=str(capture),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            arguments = json.loads(capture.read_text())
            self.assertIn("--event", arguments)
            self.assertEqual(arguments[arguments.index("--event") + 1], "pull_request")
            self.assertEqual(arguments[arguments.index("--head") + 1], "source-head")

    def test_ci_has_read_only_permissions_and_no_deploy_or_duplicate_frontend_gate(self):
        """CI 新增写权限、发布/SSH 命令或重复执行构建检查时失败。"""
        source = WORKFLOW.read_text(encoding="utf-8")
        self.assertRegex(source, r"permissions:\s*\n  contents: read\b")
        self.assertNotRegex(source, r"(?i)secrets\.|: write\b|write-all|\bssh\b|\bscp\b|tools/(?:deploy|release)\.py")
        self.assertNotIn("npm --prefix frontend run check", source)
        self.assertNotIn("node --test", source)
        self.assertEqual(source.count("npm --prefix frontend run build"), 1)
        frontend = job_source("frontend")
        self.assertIn("git diff --exit-code", frontend)
        self.assertIn("git ls-files --others --exclude-standard", frontend)
        for path in (
            "webui/static/console/",
            "frontend/src/api/schema.d.ts",
            "frontend/src/api/*-schema.d.ts",
            "frontend/src/generated/task-error-labels.json",
            "frontend/src/generated/task-diagnostic-labels.json",
            "frontend/src/generated/account-filter-metadata.json",
        ):
            self.assertIn(path, frontend)


if __name__ == "__main__":
    unittest.main()
