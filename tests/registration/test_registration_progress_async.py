"""异步、去重与合并的注册进度调度回归测试。"""
from __future__ import annotations

from contextlib import ExitStack
import threading
import time
import unittest
from unittest.mock import patch

from core import db
from core.registration import progress_async, service


class RegistrationProgressAsyncTests(unittest.TestCase):
    def tearDown(self):
        for jid in (9001, 9002, 9003, 9004, 9005):
            progress_async.deactivate_async_progress(jid, timeout=2.0)

    def test_report_job_progress_is_nonblocking_when_async_activated(self):
        written: list[tuple] = []

        def slow_update(job_id, stage, state="running", detail=None, **_kwargs):
            time.sleep(0.25)
            written.append((job_id, stage, state, detail))

        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "update_job_progress", side_effect=slow_update))
            stack.enter_context(patch("core.registration.debug.update_current_stage"))
            stack.enter_context(patch.object(service._THREAD_CTX, "job_id", 9001, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "attempt_id", None, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "step_instances", {}, create=True))
            service._bind_progress_route_context(1)
            progress_async.activate_async_progress(9001)
            start = time.monotonic()
            service.report_job_progress("email", "running", "领取中")
            service.report_job_progress("email", "success", "已领取")
            service.report_job_progress("twofa", "running", "设置 2FA")
            service.report_job_progress("twofa", "success", "2FA 完成")
            elapsed = time.monotonic() - start
            self.assertLess(elapsed, 0.08)
            self.assertTrue(progress_async.deactivate_async_progress(9001, timeout=5.0))
        self.assertEqual(
            [
                (9001, "email", "running", "领取中"),
                (9001, "email", "success", "已领取"),
                (9001, "twofa", "running", "设置 2FA"),
                (9001, "twofa", "success", "2FA 完成"),
            ],
            written,
        )

    def test_noise_filter_dedup_coalescing_and_checkpoints(self):
        first_entered = threading.Event()
        release_first = threading.Event()
        events: list[tuple] = []
        checkpoints: list[tuple] = []

        def fake_update(job_id, stage, state="running", detail=None, **_kwargs):
            events.append((stage, state, detail))
            if len(events) == 1:
                first_entered.set()
                release_first.wait(timeout=3.0)

        def fake_cp(attempt_id, checkpoint, **_kwargs):
            checkpoints.append((attempt_id, checkpoint))

        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "update_job_progress", side_effect=fake_update))
            stack.enter_context(patch("core.registration.debug.update_current_stage"))
            stack.enter_context(patch("core.storage.registration.advance_checkpoint", side_effect=fake_cp))
            stack.enter_context(patch.object(service._THREAD_CTX, "job_id", 9002, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "attempt_id", 77, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "run_id", 88, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "execution_id", "exec-2", create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "step_instances", {}, create=True))
            service._bind_progress_route_context(1)
            progress_async.activate_async_progress(9002)
            # 第一条占住后台线程，其余消息按去重与合并策略入队
            service.report_job_progress("network", "running", "申请 1")
            self.assertTrue(first_entered.wait(timeout=2.0))
            service.report_job_progress("network", "running", "申请 2")
            service.report_job_progress("network", "running", "申请 3")
            service.report_job_progress("bootstrap", "running", "预热开始")
            service.report_job_progress("bootstrap", "success", "预热结束")
            service.report_job_progress("authenticate", "running", "原生注册")
            service.report_job_progress("authenticate", "success", "原生完成")
            service.report_job_progress("auth_redirect", "running", "授权跳转 1")
            service.report_job_progress("auth_redirect", "running", "授权跳转 2")
            service.report_job_progress("login_password", "running", "创建密码 1")
            service.report_job_progress("login_password", "running", "创建密码 2")
            service.report_job_progress("email_otp", "running", "等待验证码")
            service.report_job_progress("token", "running", "准备写库")
            service.report_job_progress("token", "success", "落库完成")
            service.report_job_progress("bootstrap", "failed", "预热失败")
            release_first.set()
            self.assertTrue(progress_async.deactivate_async_progress(9002, timeout=5.0))

        self.assertEqual(
            [
                ("network", "running", "申请 1"),
                ("auth_redirect", "running", "授权跳转 1"),
                ("login_password", "running", "创建密码 1"),
                ("email_otp", "running", "等待验证码"),
                ("token", "success", "落库完成"),
                ("bootstrap", "failed", "预热失败"),
            ],
            events,
        )
        self.assertEqual(
            [(77, "auth_started"), (77, "otp_started"), (77, "token_obtained")],
            checkpoints,
        )

    def test_flush_drop_running_discards_stale_running_before_finish(self):
        first_entered = threading.Event()
        release_first = threading.Event()
        events: list[tuple[str, str]] = []

        def fake_update(job_id, stage, state="running", detail=None, **_kwargs):
            events.append((stage, state))
            if len(events) == 1:
                first_entered.set()
                release_first.wait(timeout=3.0)

        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "update_job_progress", side_effect=fake_update))
            stack.enter_context(patch("core.registration.debug.update_current_stage"))
            stack.enter_context(patch("core.storage.registration.advance_checkpoint"))
            stack.enter_context(patch.object(service._THREAD_CTX, "job_id", 9003, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "attempt_id", 55, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "step_instances", {}, create=True))
            service._bind_progress_route_context(1)
            progress_async.activate_async_progress(9003)
            service.report_job_progress("network", "running", "占用后台写线程")
            self.assertTrue(first_entered.wait(timeout=2.0))
            service.report_job_progress("email_otp", "running", "保留检查点")
            service.report_job_progress("plan_check", "running", "应被丢弃的 running 1")
            service.report_job_progress("twofa", "running", "应被丢弃的 running 2")
            service.report_job_progress("twofa", "success", "保留终态")
            self.assertFalse(progress_async.flush_job_progress(9003, drop_running=True, timeout=0.02))
            release_first.set()
            self.assertTrue(progress_async.flush_job_progress(9003, drop_running=False, timeout=5.0))

        self.assertEqual(
            [("network", "running"), ("email_otp", "running"), ("twofa", "success")],
            events,
        )

    def test_route_rotation_allows_new_running_on_next_route(self):
        events: list[tuple[str, str, int | None]] = []

        def fake_update(job_id, stage, state="running", detail=None, route_attempt_no=None, **_kwargs):
            events.append((stage, state, route_attempt_no))

        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "update_job_progress", side_effect=fake_update))
            stack.enter_context(patch("core.registration.debug.update_current_stage"))
            stack.enter_context(patch.object(service._THREAD_CTX, "job_id", 9004, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "attempt_id", None, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "step_instances", {}, create=True))
            progress_async.activate_async_progress(9004)
            service._bind_progress_route_context(1)
            service.report_job_progress("email", "running", "路线1首次")
            service.report_job_progress("email", "running", "路线1重复")
            self.assertTrue(progress_async.flush_job_progress(9004, timeout=3.0))
            service._bind_progress_route_context(2)
            service.report_job_progress("email", "running", "路线2首次")
            self.assertTrue(progress_async.deactivate_async_progress(9004, timeout=3.0))

        self.assertEqual(
            [("email", "running", 1), ("email", "running", 2)],
            events,
        )

    def test_async_workers_and_sync_projection_flags(self):
        self.assertEqual(10, progress_async._MAX_PROGRESS_WORKERS)
        calls: list[tuple[str, str, dict]] = []

        def capture(job_id, stage, state="running", detail=None, **kwargs):
            calls.append((stage, state, dict(kwargs)))

        with ExitStack() as stack:
            stack.enter_context(patch.object(db, "update_job_progress", side_effect=capture))
            stack.enter_context(patch("core.registration.debug.update_current_stage"))
            stack.enter_context(patch.object(service._THREAD_CTX, "job_id", 9005, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "attempt_id", None, create=True))
            stack.enter_context(patch.object(service._THREAD_CTX, "step_instances", {}, create=True))
            service._bind_progress_route_context(1)
            progress_async.activate_async_progress(9005)
            service.report_job_progress("email", "running", "异步中间进度")
            self.assertTrue(progress_async.flush_job_progress(9005, timeout=3.0))
            service._persist_job_progress(9005, "email", state="success", detail="同步直调", sync=True)
            self.assertTrue(progress_async.deactivate_async_progress(9005, timeout=3.0))

        self.assertEqual(2, len(calls))
        self.assertIs(False, calls[0][2].get("sync_projection"))
        self.assertNotIn("sync_projection", calls[1][2])
