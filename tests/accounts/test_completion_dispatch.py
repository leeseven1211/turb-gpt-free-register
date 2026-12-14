# -*- coding: utf-8 -*-
import tempfile
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from core import account_task_store
from core.storage import postgres as postgres_store
from core.operations import run_log as task_run_log
from core.operations import task_gateway
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from webui import runtime
from tests.storage_support import account_record_fixtures
from tests.accounts.completion_dispatch_completiondispatchtests_cases1 import CompletionDispatchTestsCases1
from tests.accounts.completion_dispatch_completiondispatchtests_cases2 import CompletionDispatchTestsCases2
from tests.storage_support import completion_dispatch_observations1
from tests.storage_support import completion_dispatch_nested_scenario


class CompletionDispatchTests(CompletionDispatchTestsCases1, CompletionDispatchTestsCases2, PostgresTestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        log_root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.stack.enter_context(patch.object(task_run_log, "_LOG_ROOT", log_root))
        self.stack.enter_context(patch.object(task_run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.stack.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.stack.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        # 只执行本用例显式派发的父任务，子任务保持在持久队列中。
        self.stack.enter_context(patch.object(task_gateway, "notify_dispatch"))
        # 这些用例验证协调器派发，不验证本机是否装了浏览器：按“有浏览器”部署固定能力位。
        self.stack.enter_context(patch("core.runtime.capabilities.browser_enabled", return_value=True))
        self.setup_worker = self.stack.enter_context(
            patch.object(runtime.codex_retry_service, "run_twofa_worker"),
        )
        account_task_store.init()
        operation.reset_ready()
        operation.init()
        # 注册会更新多个全局字典，测试结束后完整恢复之前的注册内容。
        for registry_name in (
            "_OPERATION_HANDLERS", "_OPERATION_HANDLER_ALLOWLISTS",
            "_OPERATION_ACTIONS", "_OPERATION_ACTION_SOURCES",
            "_DISPATCH_HANDLERS", "_DISPATCH_CAPACITY_HANDLERS",
        ):
                self.stack.enter_context(patch.dict(getattr(task_gateway, registry_name), {}))
        # 部署能力校验会读运行配置快照；测试 schema 不迁移配置库，按“未启用数据库配置”
        # 走文件/环境默认值，避免 config_not_migrated 打断派发用例。
        self.stack.enter_context(patch("config.runtime.load_values", return_value=None))
        task_gateway.register_operation_handler(
            "account_completion",
            runtime._handle_native_account_completion,
            source_systems=("webui_runtime",),
            config_allowlist=runtime._RUNTIME_CONFIG_ALLOWLIST,
        )
        self.settlement_fixture = install_native_settlement_fixture(self, timeout=10)

    def tearDown(self):
        self.settlement_fixture.close()





    def _complete_setup_behind_native_blocker(self, *, finish_before=None, legacy_collision=False):
        """真实约束冲突、依赖和 Run 续接；远端写入只用明确的合成完成事实。"""
        email = "completion-blocker@example.test"
        account_id = account_record_fixtures.create_account({
            "email": email, "access_token": "synthetic-at", "plan_check_status": "failed",
        })
        snapshot = {
            "password_enabled": False, "password_reset_enabled": False,
            "plan_check_enabled": True, "twofa_enabled": False,
            "codex_enabled": False, "refresh_at_enabled": False,
        }
        blocker = task_gateway.submit_durable_operation(
            task_type="token_refresh", account_id=account_id, email=email,
            source_system="native_operations", source_id="unrelated-native-blocker",
            resource_family="openai_interactive", dispatch=False,
        )
        self.assertTrue(blocker["accepted"])
        if legacy_collision:
            # 直接构造旧记录，避免旧 create_task 的自动 native 投影污染此模型碰撞用例。
            with postgres_store.connect() as conn, conn.cursor() as cur:
                cur.execute(
                    f"INSERT INTO {postgres_store.qualified('account_action_tasks')} "
                    "(id, task_uuid, task_type, email_snapshot, trigger, status, queued_at) "
                    "VALUES (%s, %s, 'codex_retry', 'different-legacy@example.test', 'manual', 'failed', %s)",
                    (blocker["task_id"], "legacy-id-collision", "2026-11-15T00:00:00+00:00"),
                )
            legacy = account_task_store.get_task(int(blocker["task_id"]))
            self.assertEqual("codex_retry", legacy["task_type"])
            self.assertEqual("failed", legacy["status"])
        parent = task_gateway.submit_durable_operation(
            task_type="account_completion", account_id=account_id, email=email,
            source_system="webui_runtime", source_id="completion-behind-native-blocker",
            resource_family="completion_coordinator", data={"planned_steps": ["plan_check"]},
            config_snapshot=snapshot, config_allowlist=tuple(runtime._RUNTIME_CONFIG_ALLOWLIST),
            dispatch=False,
        )
        self.assertTrue(parent["accepted"])
        original_submit = task_gateway.submit_durable_operation
        original_read = operation.get_task
        original_register = operation.register_task_dependency
        submissions = []
        finished_early = False

        def observe_real_submit(**kwargs):
            result = original_submit(**kwargs)
            submissions.append(dict(result))
            return result

        def finish_blocker_once():
            nonlocal finished_early
            if not finished_early:
                operation.finish_run(int(blocker["run_id"]), status="success", result_summary={"ok": True})
                finished_early = True

        def read_with_race(task_id, *, include_events=True):
            if finish_before == "lookup" and task_id == blocker["task_id"] and submissions:
                finish_blocker_once()
            return original_read(task_id, include_events=include_events)

        def register_with_race(**kwargs):
            if finish_before == "dependency":
                finish_blocker_once()
            return original_register(**kwargs)

        with (
            patch.object(task_gateway, "submit_durable_operation", side_effect=observe_real_submit),
            patch.object(operation, "get_task", autospec=True, side_effect=read_with_race),
            patch.object(operation, "register_task_dependency", side_effect=register_with_race),
            patch.object(task_gateway, "get_task", autospec=True,
                         side_effect=AssertionError("native IDs must not read the legacy table")),
            patch.object(task_gateway, "notify_dependency_ready"),
        ):
            result = task_gateway._execute_operation_handler("account_completion", int(parent["run_id"]))
            self.settlement_fixture.wait_for_run_released(int(parent["run_id"]))

        # 真正 create_runtime_task 的唯一约束冲突必须产生缺 source 的 busy 回执。
        self.assertEqual(1, len(submissions))
        self.assertFalse(submissions[0]["accepted"])
        self.assertTrue(submissions[0]["busy"])
        self.assertEqual(blocker["task_id"], submissions[0]["task_id"])
        self.assertNotIn("source_id", submissions[0])
        self.assertEqual("partial_success", result["status"])
        first_run = operation.get_run(int(parent["run_id"]))
        self.assertEqual(["plan_check"], first_run["result_summary"]["continuation_steps"])
        self.assertEqual(blocker["task_id"], first_run["result_summary"]["account_setup"]["task_id"])
        self.setup_worker.assert_not_called()
        edges = completion_dispatch_nested_scenario._complete_setup_behind_native_blocker_database_32(parent)
        self.assertEqual(1, len(edges))
        system, child_id, state, payload = edges[0]
        self.assertEqual(("native_operations", str(blocker["task_id"])), (system, child_id))
        self.assertEqual("ready" if finish_before else "waiting", state)
        self.assertEqual(["plan_check"], payload["remaining_steps"])
        self.assertEqual(parent["run_id"], payload["parent_run_id"])
        if finish_before:
            self.assertTrue(finished_early)
        else:
            finish_blocker_once()

        ready = operation.list_ready_task_dependencies()
        self.assertEqual(1, len(ready))
        runtime._handle_ready_completion_dependency(operation.claim_task_dependency(ready[0]["id"]))
        resumed = operation.get_task(int(parent["task_id"]), include_events=False)
        self.assertEqual(2, len(resumed["runs"]))
        self.assertNotEqual(parent["run_id"], resumed["last_run_id"])
        setup_result = task_gateway._execute_operation_handler("account_completion", int(resumed["last_run_id"]))
        self.settlement_fixture.wait_for_run_released(int(resumed["last_run_id"]))
        self.assertEqual("partial_success", setup_result["status"])
        setup_id = operation.get_run(int(resumed["last_run_id"]))["result_summary"]["account_setup"]["task_id"]
        self.assertNotEqual(blocker["task_id"], setup_id)
        setup = operation.get_task(int(setup_id), include_events=False)
        setup_run = operation.get_run(int(setup["last_run_id"]))
        self.assertEqual("account_setup_retry", setup["task_type"])
        self.assertEqual(["plan_check"], setup_run["data"]["steps"])
        self.assertEqual("openai_interactive", setup_run["resource_family"])

        account_record_fixtures.update_account(account_id, {"plan_check_status": "success"})
        operation.finish_run(int(setup["last_run_id"]), status="success", result_summary={"ok": True})
        ready = operation.list_ready_task_dependencies()
        self.assertEqual(1, len(ready))
        runtime._handle_ready_completion_dependency(operation.claim_task_dependency(ready[0]["id"]))
        closing = operation.get_task(int(parent["task_id"]), include_events=False)
        self.assertEqual(3, len(closing["runs"]))
        final = task_gateway._execute_operation_handler("account_completion", int(closing["last_run_id"]))
        self.assertEqual("success", final["status"])
        completed = operation.get_task(int(parent["task_id"]), include_events=False)
        self.assertEqual("success", completed["status"])
        self.assertFalse(completed["result_summary"].get("awaiting_steps"))
        self.assertEqual([], completed["result_summary"]["pending_steps"])
        self.assertEqual([], operation.list_ready_task_dependencies())
        self.setup_worker.assert_not_called()
        observed_1 = completion_dispatch_observations1._complete_setup_behind_native_blocker_observations_69(account_id)
        self.assertEqual(1, observed_1)
