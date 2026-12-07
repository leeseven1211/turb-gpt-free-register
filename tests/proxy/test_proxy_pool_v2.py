import queue
from datetime import datetime, timedelta
from unittest.mock import patch

from core.proxy import pool_v2


def _state(key: str, country: str = "IN") -> pool_v2.ProducerState:
    return pool_v2.ProducerState(
        key=key,
        provider="711proxy",
        options={"protocol": "http", "session_minutes": 30, "region": country},
        country=country,
        queue=queue.Queue(),
    )


def test_pick_state_prefers_largest_need_and_ignores_empty_queues():
    first = _state("first")
    second = _state("second")
    empty = _state("empty")
    first.queue.put(({"resource_id": "a"}, "1.1.1.1:8000"))
    second.queue.put(({"resource_id": "b"}, "2.2.2.2:8000"))

    needs = {"first": 3, "second": 9, "empty": 20}
    with patch.dict(pool_v2._STATES, {"first": first, "second": second, "empty": empty}, clear=True), patch.object(
        pool_v2, "_need_for_state", side_effect=lambda state, policy: needs[state.key]
    ):
        assert pool_v2._pick_state() is second


def test_validate_and_publish_success():
    state = _state("ok")
    slot = {"resource_id": "slot-1"}
    with patch.object(pool_v2.lease_store, "reserve_pending") as reserve, patch.object(
        pool_v2, "_preflight_ok", return_value=(True, "chatgpt_preflight_ok")
    ), patch.object(pool_v2.lease_store, "activate") as activate, patch.object(
        pool_v2.store, "publish", return_value=True
    ) as publish, patch(
        "core.proxy.provider._validate_proxy_with_retries", return_value=("1.2.3.4", "IN")
    ):
        pool_v2._validate_and_publish(state, slot, "1.2.3.4:8000")

    reserve.assert_called_once()
    activate.assert_called_once()
    publish.assert_called_once()


def test_validate_and_publish_failure_fails_slot():
    state = _state("fail")
    slot = {"resource_id": "slot-2"}
    with patch.object(pool_v2.lease_store, "reserve_pending") as reserve, patch.object(
        pool_v2.lease_store, "abort"
    ) as abort, patch.object(pool_v2.store, "fail_slot") as fail_slot, patch(
        "core.proxy.provider._validate_proxy_with_retries", side_effect=RuntimeError("boom")
    ):
        pool_v2._validate_and_publish(state, slot, "5.6.7.8:8000")

    reserve.assert_called_once()
    abort.assert_called_once()
    fail_slot.assert_called_once()


def test_pool_dispatch_flag_requires_supply_source():
    from core.proxy import pool

    with patch("config.proxy.PROXY_POOL_ENGINE", "v2"), patch.object(
        pool, "pool_source", return_value="711proxy"
    ):
        assert pool._v2_enabled() is True
    with patch("config.proxy.PROXY_POOL_ENGINE", "v2"), patch.object(
        pool, "pool_source", return_value="manual"
    ):
        assert pool._v2_enabled() is False


def test_ensure_pending_keeps_whole_supplier_batch_without_refetch():
    state = _state("jp", country="JP")
    endpoints = [f"10.0.0.{i}:8000" for i in range(100)]
    policy = {"batch_size": 100, "pending_min_remaining": 600}
    with patch(
        "core.proxy.supply.request_candidate_endpoints", return_value=endpoints
    ) as request:
        assert pool_v2._ensure_pending(state, policy) is True
        assert len(state.pending) == 100
        assert pool_v2._ensure_pending(state, policy) is False
    request.assert_called_once()


def test_ensure_pending_discards_near_expiry_and_requests_new_batch():
    state = _state("jp", country="JP")
    state.pending.append(
        pool_v2.PendingEndpoint(
            "10.0.0.1:8000",
            acquired_at=datetime.now() - timedelta(minutes=25),
            expires_at=datetime.now() + timedelta(minutes=5),
        )
    )
    policy = {"batch_size": 100, "pending_min_remaining": 600}
    with patch(
        "core.proxy.supply.request_candidate_endpoints", return_value=["10.0.0.2:8000"]
    ) as request:
        assert pool_v2._ensure_pending(state, policy) is True
    request.assert_called_once()
    assert [item.endpoint for item in state.pending] == ["10.0.0.2:8000"]


def test_validate_and_publish_preserves_supplier_session_times():
    state = _state("jp", country="JP")
    slot = {"resource_id": "slot-time"}
    acquired = datetime.now() - timedelta(minutes=12)
    expires = acquired + timedelta(minutes=30)
    with patch.object(pool_v2.lease_store, "reserve_pending") as reserve, patch.object(
        pool_v2, "_preflight_ok", return_value=(True, "chatgpt_preflight_ok")
    ), patch.object(pool_v2.lease_store, "activate"), patch.object(
        pool_v2.store, "publish", return_value=True
    ), patch(
        "core.proxy.provider._validate_proxy_with_retries", return_value=("1.2.3.4", "JP")
    ):
        pool_v2._validate_and_publish(
            state, slot, "1.2.3.4:8000", acquired_at=acquired, expires_at=expires,
        )
    assert reserve.call_args.kwargs["acquired_at"] == acquired.isoformat()
    assert reserve.call_args.kwargs["expires_at"] == expires.isoformat()
