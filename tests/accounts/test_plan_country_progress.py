"""验证国家等待切片、同 Run 恢复与请求次数的持久预算。"""
from contextlib import nullcontext
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.accounts.plans import client as chatgpt_plan, service as plan_check_service
from core.storage.operations import store as operation
from core.storage.accounts import plan_countries
from tests.support_account_route_fixture import AccountRouteContext, account_route_resources
from tests.support_pg import PostgresTestCase
from tests.accounts.test_plan_country_check import offer_result
from tests.storage_support import account_record_fixtures
from tests.accounts.plan_country_progress_countryprogresstests_cases1 import CountryProgressTestsCases1
from tests.accounts.plan_country_progress_countryprogresstests_cases2 import CountryProgressTestsCases2


class CountryProgressTests(CountryProgressTestsCases1, CountryProgressTestsCases2, PostgresTestCase):
    def setUp(self):
        self.account_id = account_record_fixtures.create_account({
            "email": "progress@example.test", "access_token": "synthetic-token", "plan_check_status": "queued",
        })
        self.clock = datetime.now().timestamp()
        self.reporter = SimpleNamespace(stage=Mock(), note=Mock(), resource=Mock(), finish=Mock())

    def fence(self):
        task = operation.create_runtime_task(task_type="plan_check", account_id=self.account_id,
                                             email="progress@example.test", trigger="manual")
        run_id = int(task["run"]["id"])
        operation.claim_run(run_id, execution_id="test-worker", worker_pid=1)
        token = operation.acquire_account_lease(account_id=self.account_id, run_id=run_id)
        return {"run_id": run_id, "execution_id": "test-worker", "lease_token": token}

    def route(self, country):
        return SimpleNamespace(proxy_url=country, region=country, release=Mock(),
                               public_dict=lambda: {"proxy_region": country, "proxy_provider": "1024proxy"})

    def sleep(self, seconds):
        self.clock += seconds

    def execute(self, acquire, *, countries=None, fence=None, query=None, real_rate=False, context=None):
        delivered_routes = []
        if context is not None:
            context = AccountRouteContext(
                run_id=fence["run_id"], execution_id=fence["execution_id"],
                checkpoint=context.checkpoint,
            )

            def recorded_acquire(**kwargs):
                route = acquire(**kwargs)
                delivered_routes.append(route)
                return route
        else:
            recorded_acquire = acquire
        with (
            patch("time.time", side_effect=lambda: self.clock),
            patch("time.monotonic", side_effect=lambda: self.clock),
            patch.object(plan_check_service.time, "sleep", side_effect=self.sleep),
            patch("core.proxy.account_routes.acquire_account_proxy", side_effect=recorded_acquire),
            patch.object(plan_check_service, "check_account_plan", side_effect=query or (lambda token, **kw: offer_result(kw["proxy"]))),
            nullcontext() if real_rate else patch.object(plan_check_service, "_wait_for_rate_slot"),
            account_route_resources(self, context, routes=delivered_routes) if context is not None else nullcontext(),
        ):
            return plan_check_service._run_country_plan_checks(
                account_id=self.account_id, email="progress@example.test", access_token="synthetic-token",
                trigger="manual", proxy=None, timezone_offset_min="-", countries=countries or ["JP", "VN"],
                reporter=self.reporter, operation_context=context, config_snapshot={"country_wait_timeout": 60,
                "min_interval": 0, "jitter": 0,
                "plan_check_max_attempts": 2, "plan_check_retry_delay": 0}, proxy_source="provider:1024proxy", fence=fence,
            )










    def prepare_near_deadline(self):
        fence = self.fence()
        with patch("time.time", side_effect=lambda: self.clock):
            _, progress = plan_countries.initialize_country_checks(
                self.account_id, ["JP"], fence=fence, budget_seconds=120,
            )
        self.clock += 112
        return fence, progress["deadline_at"]

    def execute_real_checker(self, fence, get, *, real_rate=False, context=None):
        env = SimpleNamespace(get=get, session=SimpleNamespace(close=lambda: None),
                              js_timezone_offset_min=lambda: "0")
        route = self.route("JP")
        route.proxy_url = "http://proxy.invalid:8080"
        with (
            patch.object(chatgpt_plan, "BrowserSession", return_value=env),
            patch.object(chatgpt_plan, "_common_headers", return_value={}),
            patch.object(chatgpt_plan, "_quota_headers", return_value={}),
        ):
            return self.execute(lambda **kw: route, countries=["JP"], fence=fence,
                                query=chatgpt_plan.check_account_plan, real_rate=real_rate, context=context)

    def response(self, url):
        payload = {"accounts": {"default": {"account": {"plan_type": "free"}}}} if "accounts/check" in url else {}
        return SimpleNamespace(status_code=200, text="{}", json=lambda: payload)
