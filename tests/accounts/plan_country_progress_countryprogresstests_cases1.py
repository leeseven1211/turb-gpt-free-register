from types import SimpleNamespace
from unittest.mock import patch
from core.accounts.plans import service as plan_check_service
from core.storage.operations import store as operation
from core.storage.accounts import plan_countries
from tests.accounts.test_plan_country_check import offer_result
from tests.storage_support import account_record_fixtures

"""验证国家等待切片、同 Run 恢复与请求次数的持久预算。"""



class CountryProgressTestsCases1:
    def test_first_supply_slice_yields_to_next_country_then_retries_missing_country(self):
        # 若首国仍独占完整 60 秒等待，VN 的查询会晚于五秒，且 JP 没有公平补试。
        events = []
        def acquire(**kwargs):
            country = kwargs["region"]
            events.append((country, kwargs["timeout"], self.clock))
            if len(events) == 1:
                self.clock += kwargs["timeout"]
                raise TimeoutError("库存暂缺")
            return self.route(country)
        result = self.execute(acquire)
        self.assertEqual(["JP", "VN", "JP"], [item[0] for item in events])
        self.assertEqual(5, events[0][1])
        self.assertEqual(5, events[1][2] - events[0][2])
        self.assertEqual(2, result["country_success_count"])

    def test_same_run_resume_keeps_success_and_interrupted_wait_budget(self):
        # 若初始化重置已成功国家或未结算切片，恢复会多查 JP 或返还 VN 的 5 秒。
        fence = self.fence()
        seen = []
        def interrupted(**kwargs):
            seen.append(kwargs["region"])
            if kwargs["region"] == "VN":
                self.clock += 5
                raise KeyboardInterrupt()
            return self.route(kwargs["region"])
        with self.assertRaises(KeyboardInterrupt):
            self.execute(interrupted, fence=fence)
        def resume(**kwargs):
            seen.append(kwargs["region"])
            self.clock += kwargs["timeout"]
            raise TimeoutError("库存暂缺")
        self.execute(resume, fence=fence)
        progress = operation.get_run(fence["run_id"])["data"]["plan_country_progress"]
        self.assertEqual(1, seen.count("JP"))
        self.assertEqual(60, progress["countries"]["VN"]["wait_used"])
        self.assertTrue(progress["countries"]["JP"]["success"])

    def test_transport_rotations_share_single_country_frozen_http_limit(self):
        # 若每条线路重新获得两次内部重试，则实际请求会超过冻结的两次。
        fence = self.fence()
        calls = []
        routes = []
        def acquire(**kwargs):
            route = self.route(kwargs["region"])
            routes.append(route)
            return route
        def query(token, **kwargs):
            calls.append(kwargs["max_attempts"])
            return {"ok": False, "retryable": True, "proxy_transport_failure": True,
                    "error": "TLS 连接失败", "attempt_count": 1}
        result = self.execute(acquire, countries=["JP"], fence=fence, query=query)
        self.assertEqual([1, 1], calls)
        self.assertFalse(result["ok"])
        self.assertEqual(2, len(routes))
        self.assertTrue(all(route.release.call_args.kwargs.get("fault") for route in routes))
        progress = operation.get_run(fence["run_id"])["data"]["plan_country_progress"]
        self.assertEqual(2, progress["countries"]["JP"]["http_attempts"])
        self.assertEqual("TLS 连接失败", progress["countries"]["JP"]["history"][0]["error"])

    def test_failed_acquisition_settles_slice_and_does_not_leave_restart_reservation(self):
        # 普通选路错误已经收口，不能留下未结算切片供重启再次扣费。
        fence = self.fence()
        def acquire(**kwargs):
            self.clock += 1
            raise ValueError("所选来源不支持目标国家")
        self.execute(acquire, countries=["JP"], fence=fence)
        state = operation.get_run(fence["run_id"])["data"]["plan_country_progress"]["countries"]["JP"]
        self.assertIsNone(state["wait_slice_started_at"])
        self.assertEqual(1, state["wait_used"])
        self.assertFalse(state["pending"])

    def test_explicit_http_failures_do_not_rotate_even_when_marked_retryable(self):
        for status in (401, 403, 429):
            with self.subTest(http_status=status):
                calls = []
                def query(token, **kwargs):
                    calls.append(kwargs["proxy"])
                    return {"ok": False, "retryable": True, "http_status": status, "error": f"HTTP {status}"}
                result = self.execute(lambda **kw: self.route(kw["region"]), countries=["JP"], query=query)
                self.assertEqual(["JP"], calls)
                self.assertFalse(result["ok"])
                self.assertEqual(status, account_record_fixtures.snapshot_account(self.account_id)["plan_check_country_results"][0]["http_status"])

    def test_immediate_supply_failure_waits_between_slices_and_never_exceeds_sixty_seconds(self):
        events = []
        def acquire(**kwargs):
            events.append((self.clock, kwargs["timeout"]))
            raise TimeoutError("库存暂缺")
        self.execute(acquire, countries=["JP"])
        self.assertEqual(12, len(events))
        self.assertEqual(60, sum(item[1] for item in events))
        self.assertGreaterEqual(events[-1][0] - events[0][0], 55)

    def test_initialization_and_resumption_preserve_original_run_deadline(self):
        fence = self.fence()
        with patch("time.time", side_effect=lambda: self.clock):
            _, first = plan_countries.initialize_country_checks(self.account_id, ["JP"], fence=fence,
                                                               wait_seconds=60, max_attempts=2, budget_seconds=150)
            self.clock += 10
            _, second = plan_countries.initialize_country_checks(self.account_id, ["JP", "VN"], fence=fence,
                                                                wait_seconds=300, max_attempts=4, budget_seconds=999)
        self.assertEqual(first["deadline_at"], second["deadline_at"])
        self.assertEqual(60, second["wait_limit"])
        self.assertEqual(2, second["max_attempts"])
        self.assertEqual(["JP"], list(second["countries"]))

    def test_stale_execution_cannot_consume_budget_and_new_run_starts_independently(self):
        from core.storage import postgres as postgres_store
        fence = self.fence()
        _, first = plan_countries.initialize_country_checks(self.account_id, ["JP"], fence=fence)
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {operation._table('operation_runs')} SET execution_id=%s WHERE id=%s", ("replacement", fence["run_id"]))
        with self.assertRaises(plan_check_service.account_task_store.OperationLeaseLost):
            plan_countries.update_country_progress(self.account_id, "JP", first, action="http_start", fence=fence)
        unchanged = operation.get_run(fence["run_id"])["data"]["plan_country_progress"]
        self.assertEqual(0, unchanged["countries"]["JP"]["http_attempts"])
        replacement = {**fence, "execution_id": "replacement"}
        plan_countries.update_country_progress(self.account_id, "JP", first, action="http_start", fence=replacement)
        operation.release_account_lease(run_id=fence["run_id"], lease_token=fence["lease_token"])
        operation.finish_run(fence["run_id"], status="failed", message="测试收口")
        retry = operation.retry_runtime_task(operation.get_run(fence["run_id"])["task_id"])
        retry_id = int(retry["id"])
        operation.claim_run(retry_id, execution_id="retry-worker", worker_pid=1)
        retry_token = operation.acquire_account_lease(account_id=self.account_id, run_id=retry_id)
        fresh_fence = {"run_id": retry_id, "execution_id": "retry-worker", "lease_token": retry_token}
        _, fresh = plan_countries.initialize_country_checks(self.account_id, ["JP"], fence=fresh_fence)
        self.assertEqual(0, fresh["countries"]["JP"]["http_attempts"])
        self.assertEqual(0, fresh["countries"]["JP"]["wait_used"])
        self.assertEqual(1, operation.get_run(fence["run_id"])["data"]["plan_country_progress"]["countries"]["JP"]["http_attempts"])

    def test_account_and_quota_requests_together_fit_remaining_run_deadline(self):
        # 套餐成功后还会调用一次额度接口，两个 timeout 不能各自取完整剩余期限。
        fence = self.fence()
        with patch("time.time", side_effect=lambda: self.clock):
            _, progress = plan_countries.initialize_country_checks(self.account_id, ["JP"], fence=fence, budget_seconds=120)
        self.clock += 112
        def query(token, **kwargs):
            self.clock += kwargs["timeout"] * 2
            return offer_result("JP")
        result = self.execute(lambda **kw: self.route(kw["region"]), countries=["JP"], fence=fence, query=query)
        self.assertTrue(result["ok"])
        self.assertLessEqual(self.clock, progress["deadline_at"])

    def test_rate_wait_stops_at_original_deadline_without_http(self):
        # 共享限速槽在期限之后时，应在原期限收口，不持有线路继续睡完整个槽。
        fence, deadline = self.prepare_near_deadline()
        requests = []
        def get(url, **kwargs):
            requests.append(url)
            return self.response(url)
        with patch.object(plan_check_service, "_NEXT_REQUEST_AT", deadline + 4):
            result = self.execute_real_checker(fence, get, real_rate=True)
        self.assertFalse(result["ok"])
        self.assertEqual([], requests)
        self.assertLessEqual(self.clock, deadline)

    def test_rate_wait_checks_cancel_before_reserved_slot_arrives(self):
        # 限速等待中应每个短片段检查取消，不能直到共享槽到达才响应。
        fence, deadline = self.prepare_near_deadline()
        cancel_at = self.clock + 1
        def checkpoint(message):
            if self.clock >= cancel_at:
                raise plan_check_service.OperationCancelled("用户取消测试")
        with patch.object(plan_check_service, "_NEXT_REQUEST_AT", deadline + 4):
            with self.assertRaises(plan_check_service.OperationCancelled):
                self.execute_real_checker(fence, lambda *args, **kw: self.fail("取消后不应发起 HTTP"),
                                          real_rate=True, context=SimpleNamespace(checkpoint=checkpoint))
        self.assertLessEqual(self.clock, cancel_at + .25)

    def test_real_checker_deducts_http_start_transaction_latency(self):
        # http_start 事务耗时必须从两次真实 GET 的共享期限扣除。
        fence, deadline = self.prepare_near_deadline()
        actual_update = plan_countries.update_country_progress
        requests = []
        def update(*args, **kwargs):
            result = actual_update(*args, **kwargs)
            if kwargs["action"] == "http_start":
                self.clock += 3
            return result
        def get(url, **kwargs):
            requests.append(kwargs["timeout"])
            self.clock += kwargs["timeout"]
            return self.response(url)
        with patch.object(plan_countries, "update_country_progress", side_effect=update):
            result = self.execute_real_checker(fence, get)
        self.assertTrue(result["ok"])
        self.assertEqual(2, len(requests))
        self.assertLessEqual(self.clock, deadline)

    def test_expired_http_start_transaction_does_not_send_http(self):
        # 预占事务用尽原期限后，不应再用事务前取得的 timeout 发起请求。
        fence, deadline = self.prepare_near_deadline()
        actual_update = plan_countries.update_country_progress
        requests = []
        def update(*args, **kwargs):
            result = actual_update(*args, **kwargs)
            if kwargs["action"] == "http_start":
                self.clock = deadline + 1
            return result
        def get(url, **kwargs):
            requests.append(url)
            return self.response(url)
        with patch.object(plan_countries, "update_country_progress", side_effect=update):
            result = self.execute_real_checker(fence, get)
        self.assertFalse(result["ok"])
        self.assertEqual([], requests)

    def test_real_http_observes_running_country_in_account_and_run(self):
        # 实际 HTTP 开始后，账号行与 Run 预算行都必须表示 running。
        fence, _ = self.prepare_near_deadline()
        observed = []
        def get(url, **kwargs):
            account = account_record_fixtures.snapshot_account(self.account_id)
            progress = operation.get_run(fence["run_id"])["data"]["plan_country_progress"]
            observed.append((account["plan_check_country_results"][0]["status"],
                             progress["countries"]["JP"]["status"]))
            return self.response(url)
        result = self.execute_real_checker(fence, get)
        self.assertTrue(result["ok"])
        self.assertEqual([("running", "running"), ("running", "running")], observed)

    def test_real_checker_shares_deadline_after_response_parsing_delay(self):
        # 首次 GET 之后的解析耗时也必须扣除，第二次 GET 不能使用旧剩余额度。
        fence, deadline = self.prepare_near_deadline()
        requests = []
        def get(url, **kwargs):
            requests.append(kwargs["timeout"])
            self.clock += kwargs["timeout"]
            response = self.response(url)
            if "accounts/check" in url:
                actual_json = response.json
                def delayed_json():
                    self.clock += 3
                    return actual_json()
                response.json = delayed_json
            return response
        result = self.execute_real_checker(fence, get)
        self.assertTrue(result["ok"])
        self.assertEqual(2, len(requests))
        self.assertLessEqual(self.clock, deadline)

    def test_real_checker_does_not_report_success_after_deadline(self):
        # 即便底层 I/O 迟到返回 200，也不能在原 Run 期限以后记为成功。
        fence, deadline = self.prepare_near_deadline()
        def get(url, **kwargs):
            self.clock = deadline + 1
            return self.response(url)
        result = self.execute_real_checker(fence, get)
        self.assertFalse(result["ok"])
