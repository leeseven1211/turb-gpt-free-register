"""独立代理池的跨线程容量、领取和恢复边界。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import threading
import uuid
from unittest.mock import patch

from tests.support_pg import PostgresTestCase
from core.proxy import pool as proxy_pool, pool_v2
from core.storage.proxy import pool as store, leases as proxy_lease_store
from core.proxy.provider import ProxyLease


from tests.storage_support import proxy_record_facts


class ProxyResourcePoolTestsCases3:
    def test_supply_requests_larger_window_and_validates_only_new_candidates(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from unittest.mock import Mock
        from urllib.parse import parse_qs, urlparse
        from core.proxy import supply as proxy_supply

        now = datetime.now()
        for number in (1, 2):
            proxy_lease_store.reserve_pending(
                lease_id=f"occupied-{number}", provider="1024proxy",
                endpoint=f"192.0.2.{number}:80", proxy_url=f"http://192.0.2.{number}:80",
                acquired_at=now.isoformat(),
                expires_at=(now + timedelta(minutes=30)).isoformat(),
                purpose="pool-reserve",
            )
        response = SimpleNamespace(
            text="192.0.2.1:80\n192.0.2.2:80\n192.0.2.3:80\n192.0.2.4:80",
            raise_for_status=lambda: None,
        )
        session = Mock()
        session.get.return_value = response
        validate = Mock(side_effect=[("198.51.100.3", "US"), ("198.51.100.4", "US")])
        with patch("core.proxy.provider._direct_session", return_value=nullcontext(session)), \
             patch("core.proxy.provider._validate_proxy_with_retries", validate), \
             patch("core.proxy.provider._LAST_ACQUIRE_AT", 0):
            leases = list(proxy_supply.fetch_candidates(
                {"api_url": "https://example.test/api?time=7", "protocol": "http",
                 "region": "US", "session_minutes": 30},
                count=2, candidate_count=4,
            ))

        self.assertEqual([lease.endpoint for lease in leases], ["192.0.2.3:80", "192.0.2.4:80"])
        self.assertEqual(validate.call_count, 2)
        self.assertEqual(
            [call.args[0] for call in validate.call_args_list],
            ["http://192.0.2.3:80", "http://192.0.2.4:80"],
        )
        query = parse_qs(urlparse(session.get.call_args.args[0]).query)
        self.assertEqual(query["time"], ["30"])
        self.assertEqual(query["num"], ["4"])

    def test_supply_reports_duplicate_candidate_window(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from unittest.mock import Mock
        from core.proxy import supply as proxy_supply

        now = datetime.now()
        for number in (1, 2):
            proxy_lease_store.reserve_pending(
                lease_id=f"occupied-only-{number}", provider="1024proxy",
                endpoint=f"192.0.2.{number}:80", proxy_url=f"http://192.0.2.{number}:80",
                acquired_at=now.isoformat(),
                expires_at=(now + timedelta(minutes=30)).isoformat(),
                purpose="pool-reserve",
            )
        response = SimpleNamespace(
            text="192.0.2.1:80\n192.0.2.2:80", raise_for_status=lambda: None,
        )
        session = Mock()
        session.get.return_value = response
        with patch("core.proxy.provider._direct_session", return_value=nullcontext(session)), \
             patch("core.proxy.provider._validate_proxy_with_retries", side_effect=AssertionError("重复候选不应验证")), \
             patch("core.proxy.provider._LAST_ACQUIRE_AT", 0):
            with self.assertRaises(proxy_supply.ProxySupplyDuplicateCandidatesError) as raised:
                list(proxy_supply.fetch_candidates(
                    {"api_url": "https://example.test/api", "protocol": "http",
                     "region": "US", "session_minutes": 30}, count=2,
                ))
        self.assertEqual(raised.exception.code, "supply_candidates_duplicate")
