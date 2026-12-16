"""代理池共享检测线程、预检和已预留候选发布。"""
from __future__ import annotations

from datetime import datetime, timedelta
import queue
import time
import uuid
from urllib.parse import urlsplit

from core.proxy.pool_producer import ProducerState, _CandidateFailure
from core.proxy.sources import get_source
from core.storage.proxy import leases as lease_store
from core.storage.proxy import pool as store


def _worker_loop(index: int) -> None:
    from core.proxy import pool_v2 as engine

    while not engine._STOP.is_set():
        try:
            state = engine._pick_state()
            if state is None:
                engine._STOP.wait(0.2)
                continue
            try:
                slot, pending = state.queue.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                engine._validate_and_publish(
                    state, slot, pending.endpoint,
                    acquired_at=pending.acquired_at, expires_at=pending.expires_at,
                )
            finally:
                state.queue.task_done()
        except Exception as exc:
            engine.logger.warning("代理池 v2 worker=%s 异常：%s", index, type(exc).__name__)
            engine._STOP.wait(0.2)


def _preflight_ok(proxy_url: str, mode: str, timeout: float) -> tuple[bool, str]:
    if mode == "off":
        return True, "off"
    if mode == "rust":
        from core.proxy.preflight import registration_target_preflight

        result = registration_target_preflight(proxy_url, timeout=timeout)
        return result.ok, result.code
    from core.proxy.preflight import _http_preflight

    result = _http_preflight(proxy_url, timeout=timeout)
    return result.ok, result.code


def _validate_and_publish(
    state: ProducerState, slot: dict, endpoint: str,
    *, acquired_at: datetime | None = None, expires_at: datetime | None = None,
) -> None:
    """供应商和手动 URL 共用持久租约准入，仅按实际出口国家发布。"""
    from core.proxy import pool_v2 as engine, provider as proxy_provider

    lease_id = uuid.uuid4().hex
    reserved = False
    published = False

    def checkpoint() -> None:
        if engine._state_cancelled(state):
            raise _CandidateFailure("supply_cancelled")

    try:
        checkpoint()
        policy = engine._policy()
        manual = state.provider == "proxy_pool"
        source = get_source(state.provider if not manual else "1024proxy")
        source_settings = source.settings()
        if manual:
            proxy_url = endpoint
            parsed = urlsplit(proxy_url)
            if not parsed.hostname or not parsed.port or not parsed.scheme:
                raise _CandidateFailure("proxy_url_invalid")
            endpoint = f"{parsed.hostname}:{parsed.port}"
            lifetime = max(policy["min_ttl"] * 2, policy["max_idle"] * 2, 600)
        else:
            minutes = max(1, min(source.max_session_minutes, int(state.options["session_minutes"])))
            lifetime = minutes * 60
            protocol = source.normalize_protocol(state.options["protocol"])
            proxy_url = f"{protocol}://{endpoint}"
        # 供应商寿命从申请时开始，排队和检测都不能重置原有会话时间。
        acquired_at = acquired_at or datetime.now()
        expires_at = expires_at or (acquired_at + timedelta(seconds=lifetime))
        if expires_at <= datetime.now() + timedelta(seconds=policy["min_ttl"]):
            raise _CandidateFailure("proxy_candidate_expired")
        lease_store.reserve_pending(
            lease_id=lease_id, provider=state.provider, endpoint=endpoint,
            proxy_url=proxy_url, acquired_at=acquired_at.isoformat(),
            expires_at=expires_at.isoformat(), purpose="pool-reserve",
        )
        reserved = True
        checkpoint()
        validate_timeout = min(float(source_settings["api_timeout"]), 12.0)
        exit_ip, region = proxy_provider._validate_proxy_with_retries(
            proxy_url, validate_timeout,
            attempts=1 if manual else int(source_settings["validate_attempts"]),
            deadline=time.monotonic() + validate_timeout,
        )
        checkpoint()
        if not exit_ip:
            raise _CandidateFailure("proxy_exit_ip_missing")
        try:
            actual_region = engine._pool_module()._normalize_country(region, allow_empty=False)
        except ValueError:
            raise _CandidateFailure("proxy_exit_region_invalid") from None
        if state.country and actual_region != state.country:
            raise _CandidateFailure("proxy_exit_region_mismatch")
        ok, code = engine._preflight_ok(proxy_url, policy["preflight_mode"], min(10.0, validate_timeout))
        checkpoint()
        if not ok:
            raise _CandidateFailure(code)
        if expires_at <= datetime.now() + timedelta(seconds=policy["min_ttl"]):
            raise _CandidateFailure("proxy_candidate_expired")
        lease_store.activate(
            lease_id=lease_id, exit_ip=exit_ip, region=actual_region,
            expires_at=expires_at.isoformat(),
        )
        checkpoint()
        lease = proxy_provider.ProxyLease(
            lease_id=lease_id, provider=state.provider, proxy_url=proxy_url,
            endpoint=endpoint, acquired_at=acquired_at, expires_at=expires_at,
            exit_ip=exit_ip, region=actual_region, state="leased",
            metadata={"persistent_lease": True},
        )
        if not store.publish(slot, lease):
            raise _CandidateFailure("proxy_pool_slot_expired")
        published = True
    except BaseException as exc:
        if reserved and not published:
            try:
                lease_store.abort(lease_id)
            except Exception:
                engine.logger.warning("代理池 v2 清理未发布租约失败：country=%s", state.country)
        store.fail_slot(slot, str(getattr(exc, "code", "") or type(exc).__name__)[:80])
        if not isinstance(exc, Exception):
            raise
