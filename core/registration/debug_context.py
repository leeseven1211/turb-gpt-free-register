"""当前线程的注册调试会话绑定与协议观测。"""
from __future__ import annotations

from typing import Any
import contextvars

from core.registration.debug_bindings import api
from core.registration.debug_session import RegistrationDebugSession


def activate_for_job(job: dict) -> contextvars.Token | None:
    # ThreadPoolExecutor 会复用工作线程。若上一个任务在异常/中断路径
    # 没有成功 reset ContextVar，当前任务不能继承那个任务的调试会话；否则
    # 即使本任务关闭了诊断，Roxy 启动逻辑仍会把它误判为调试任务。
    stale_session = api._CURRENT_SESSION.get()
    if stale_session is not None:
        try:
            stale_session.finalize(status="interrupted")
        except Exception:
            api.logger.exception("清理遗留注册调试会话失败：job_id=%s", getattr(stale_session, "job_id", "-"))
        finally:
            api._CURRENT_SESSION.set(None)

    debug_enabled = bool(job.get("debug_enabled", False))
    failure_diagnostics_enabled = bool(getattr(api._cfg, "REGISTRATION_FAILURE_DIAGNOSTICS_ENABLED", True))
    if not debug_enabled and not failure_diagnostics_enabled:
        return None
    session = api.RegistrationDebugSession(
        job,
        capture_mode="full" if debug_enabled else "failure_only",
    )
    with api._ACTIVE_LOCK:
        api._ACTIVE[session.job_id] = session
    return api._CURRENT_SESSION.set(session)


def deactivate_for_job(token: contextvars.Token | None, status: str = "") -> None:
    session = api._CURRENT_SESSION.get()
    try:
        if session is not None:
            session.finalize(status=status)
    finally:
        # 没有 token 时表示本任务没有创建调试会话；也要清空当前线程可能
        # 遗留的 ContextVar，不能让线程池把旧会话带给下一个任务。
        if token is not None:
            try:
                api._CURRENT_SESSION.reset(token)
            except Exception:
                api._CURRENT_SESSION.set(None)
        else:
            api._CURRENT_SESSION.set(None)


def current_session() -> RegistrationDebugSession | None:
    return api._CURRENT_SESSION.get()


def update_current_stage(
    stage: str,
    state: str = "running",
    detail: str | None = None,
    wait_reason: str | None = None,
) -> None:
    session = api.current_session()
    if session is not None:
        session.update_stage(stage, state=state, detail=detail, wait_reason=wait_reason)


def update_current_stage_timing(
    stage: str,
    *,
    state: str = "running",
    detail: str | None = None,
    wait_reason: str | None = None,
) -> None:
    """Stage progress entry point that carries the optional wait reason."""
    session = api.current_session()
    if session is not None:
        session.update_stage(stage, state=state, detail=detail, wait_reason=wait_reason)


def update_current_context(**kwargs: Any) -> None:
    session = api.current_session()
    if session is not None:
        session.update_context(**kwargs)


def record_email_evidence(evidence: Any) -> None:
    session = api.current_session()
    if session is not None:
        session.record_email_evidence(evidence)


def attach_current_roxy(debugger_address: str | None) -> None:
    session = api.current_session()
    if session is not None:
        session.attach_roxy(debugger_address)


def pause_current_failure(driver: Any, reason: str) -> str:
    session = api.current_session()
    if session is None:
        return "disabled"
    return session.pause_failure(driver, reason)


def capture_current_failure(reason: str, driver: Any = None) -> str:
    """普通模式失败收口入口；调试模式由原有暂停逻辑负责，不重复保留现场。"""
    session = api.current_session()
    if session is None or session.failure_captured or (
        session.capture_mode != "failure_only" and not getattr(session, "capture_without_pause", False)
    ):
        return "disabled"
    return session.pause_failure(driver, reason)


def release_job(job_id: int, action: str = "finish") -> dict:
    with api._ACTIVE_LOCK:
        session = api._ACTIVE.get(int(job_id))
    if session is None:
        return {"ok": False, "error": "调试会话不在当前进程或已经结束", "status": 409}
    return session.release(action=action)


def active_summary(job_id: int) -> dict | None:
    with api._ACTIVE_LOCK:
        session = api._ACTIVE.get(int(job_id))
    return session.summary() if session is not None else None


def record_protocol_exchange(
    *,
    method: str,
    url: str,
    started_at: float,
    request_headers: dict | None = None,
    request_body: object = None,
    response: Any = None,
    error: BaseException | None = None,
) -> None:
    session = api.current_session()
    if session is None:
        return
    elapsed_ms = round(max(0.0, api.time.perf_counter() - started_at) * 1000, 2)
    response_status = int(getattr(response, "status_code", 0) or 0) if response is not None else 0
    if session.capture_mode == "failure_only" and not error and response_status < 400:
        # 普通模式不读取成功响应正文，也不把成功请求放进内存；失败收口时
        # 只保留 HTTP 错误或传输异常的元数据。
        return
    content_type = ""
    response_headers: dict = {}
    response_body = None
    status = 0
    final_url = url
    if response is not None:
        status = response_status
        response_headers = dict(getattr(response, "headers", {}) or {})
        content_type = str(response_headers.get("content-type") or "")
        final_url = str(getattr(response, "url", "") or url)
        try:
            response_body, response_truncated = api._raw_body(getattr(response, "text", ""), content_type)
        except Exception:
            response_truncated = False
    else:
        response_truncated = False
    safe_request_body, request_truncated = api._raw_body(request_body, str((request_headers or {}).get("content-type") or ""))
    session.record_network({
        "segment": "registration_protocol",
        "stage": session.current_stage,
        "started_at": api._now_iso(),
        "method": str(method or "GET").upper(),
        "url": api._raw_url(final_url),
        "request_headers": api._raw_headers(request_headers or {}),
        "request_body": safe_request_body,
        "request_body_truncated": request_truncated,
        "status": status,
        "response_headers": api._raw_headers(response_headers),
        "response_body": response_body,
        "response_body_truncated": response_truncated,
        "duration_ms": elapsed_ms,
        "failure": f"{type(error).__name__}: {error}"[:500] if error else "",
    })
    # curl_cffi 的 redirect history 也作为独立请求事件保存，便于还原协议跳转链。
    if response is not None:
        for index, history in enumerate(list(getattr(response, "history", []) or [])):
            session.record_network({
                "segment": "registration_protocol",
                "stage": session.current_stage,
                "started_at": api._now_iso(),
                "method": str(getattr(getattr(history, "request", None), "method", "GET") or "GET"),
                "url": api._raw_url(getattr(history, "url", "")),
                "status": int(getattr(history, "status_code", 0) or 0),
                "response_headers": dict(getattr(history, "headers", {}) or {}),
                "redirect": True,
                "redirect_index": index,
            })
