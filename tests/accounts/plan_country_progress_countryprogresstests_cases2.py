from unittest.mock import patch
from core.storage.operations import store as operation
from core.storage.accounts import plan_countries

"""验证国家等待切片、同 Run 恢复与请求次数的持久预算。"""



class CountryProgressTestsCases2:
    def test_proxy_acquisition_deducts_wait_start_transaction_latency(self):
        # 切片保存后只剩一秒时，实际领取不能重新使用完整四秒切片。
        fence, deadline = self.prepare_near_deadline()
        self.clock += 4
        actual_update = plan_countries.update_country_progress
        observed = []
        def update(*args, **kwargs):
            result = actual_update(*args, **kwargs)
            if kwargs["action"] == "wait_start":
                self.clock += 3
            return result
        def acquire(**kwargs):
            observed.append((self.clock, kwargs["timeout"]))
            self.clock += kwargs["timeout"]
            raise TimeoutError("测试库存暂缺")
        with patch.object(plan_countries, "update_country_progress", side_effect=update):
            result = self.execute(acquire, countries=["JP"], fence=fence)
        self.assertFalse(result["ok"])
        self.assertEqual([(deadline - 1, 1)], observed)
        self.assertEqual(deadline, self.clock)
        state = operation.get_run(fence["run_id"])["data"]["plan_country_progress"]["countries"]["JP"]
        self.assertEqual(4, state["wait_used"])
        self.assertIsNone(state["wait_slice_started_at"])

    def test_expired_wait_start_transaction_settles_without_acquiring(self):
        # 事务耗尽原 Run 期限时，结算切片并收口，不发起过期的线路领取。
        fence, deadline = self.prepare_near_deadline()
        self.clock += 4
        actual_update = plan_countries.update_country_progress
        requests = []
        def update(*args, **kwargs):
            result = actual_update(*args, **kwargs)
            if kwargs["action"] == "wait_start":
                self.clock = deadline
            return result
        def acquire(**kwargs):
            requests.append(kwargs["timeout"])
            self.clock += kwargs["timeout"]
            raise TimeoutError("测试库存暂缺")
        with patch.object(plan_countries, "update_country_progress", side_effect=update):
            result = self.execute(acquire, countries=["JP"], fence=fence)
        self.assertFalse(result["ok"])
        self.assertEqual([], requests)
        self.assertEqual(deadline, self.clock)
        state = operation.get_run(fence["run_id"])["data"]["plan_country_progress"]["countries"]["JP"]
        self.assertEqual(4, state["wait_used"])
        self.assertIsNone(state["wait_slice_started_at"])
        self.assertFalse(state["pending"])

    def test_expired_slice_transaction_counts_wait_and_uses_next_slice(self):
        # 原 Run 尚有预算但首片段已耗尽时，先扣除五秒，再领取后续切片。
        fence = self.fence()
        actual_update = plan_countries.update_country_progress
        starts = []
        requests = []
        started_at = self.clock
        def update(*args, **kwargs):
            result = actual_update(*args, **kwargs)
            if kwargs["action"] == "wait_start":
                starts.append(self.clock)
                if len(starts) == 1:
                    self.clock += 5
            return result
        def acquire(**kwargs):
            requests.append((self.clock, kwargs["timeout"]))
            self.clock += kwargs["timeout"]
            raise TimeoutError("测试库存暂缺")
        with patch.object(plan_countries, "update_country_progress", side_effect=update):
            self.execute(acquire, countries=["JP"], fence=fence)
        self.assertEqual(12, len(starts))
        self.assertEqual(11, len(requests))
        self.assertEqual(60, self.clock - started_at)
        state = operation.get_run(fence["run_id"])["data"]["plan_country_progress"]["countries"]["JP"]
        self.assertEqual(60, state["wait_used"])
        self.assertIsNone(state["wait_slice_started_at"])
