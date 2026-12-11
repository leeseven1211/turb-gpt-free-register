"""将原邮箱与核心账号事实绑定到注册 Attempt。"""

import json
import logging

from core.registration.postprocess import decide_recovery

logger = logging.getLogger("core.registration_service")


def bind_registration_email(
    email: str,
    *,
    email_source: str | None = None,
    root_job_id: int | None = None,
) -> None:
    """Refresh B's Attempt email snapshot after the provider lease is claimed."""
    from core.registration import service

    attempt_id = getattr(service._THREAD_CTX, "attempt_id", None)
    job_id = getattr(service._THREAD_CTX, "job_id", None)
    address = str(email or "").strip()
    if attempt_id is None or not job_id or not address:
        return
    try:
        from core.storage import registration

        # ``create_attempt`` is idempotent for the original root job. 重跑子任务
        # 必须继续写回同一个 Attempt，不能各自声明一份邮箱租约。
        root_id = int(root_job_id or job_id)
        from core.email.derivation import find_binding

        binding = find_binding(address)
        lease_data = {"email_lease_id": f"root:{root_id}:{address.lower()}"}
        if binding is not None:
            lease_data.update(email_lease_id=f"allocation:{binding['id']}", email_address_id=int(binding["id"]))
        registration.create_attempt(
            address,
            email_source=email_source,
            root_job_id=root_id,
            data=lease_data,
        )
    except Exception:
        logger.exception("[Job %s] 绑定 Attempt 邮箱租约快照失败", job_id)


def persist_registration_core(
    *,
    email: str,
    access_token: str,
    totp_secret: str | None = None,
    extra: dict | None = None,
    chatgpt_session: dict | None = None,
    email_source: str | None = None,
    proxy_used: str | None = None,
) -> int:
    """Save the core account and mirror it into B's Attempt atomically where available."""
    from core.registration import service

    from core.accounts.export import persist_account_core

    attempt_id = getattr(service._THREAD_CTX, "attempt_id", None)
    recovered_core = None
    if attempt_id is not None:
        from core.storage import registration

        attempt = registration.get_attempt(int(attempt_id)) or {}
        if attempt.get("checkpoint") in {"failed", "manual_reconcile"} or getattr(service._THREAD_CTX, "execution_id", None):
            # 先在同一事务中核验恢复身份和执行实例，再写原账号 Token。
            # 拒绝必须向驱动抛出，不能先写兼容账号后再吞掉校验异常。
            recovered_core = registration.persist_core_account(
                int(attempt_id), access_token=access_token,
                account={"id": attempt.get("account_id"), "email": email,
                         **({"chatgpt_session": chatgpt_session} if chatgpt_session is not None else {}),
                         **({"totp_secret": totp_secret} if totp_secret else {}),
                         **({"email_source": email_source} if email_source else {}),
                         **({"proxy_used": proxy_used} if proxy_used else {}),
                         **({"extra_json": json.dumps(extra, ensure_ascii=False)} if extra else {})},
                run_id=getattr(service._THREAD_CTX, "run_id", None),
                job_id=getattr(service._THREAD_CTX, "job_id", None),
                execution_id=getattr(service._THREAD_CTX, "execution_id", None),
            )

    # 核心恢复确认后沿用原入口补齐账号元数据并收口邮箱素材。
    account_id = persist_account_core(
        email=email,
        access_token=access_token,
        totp_secret=totp_secret,
        extra=extra,
        chatgpt_session=chatgpt_session,
        email_source=email_source,
        proxy_used=proxy_used,
    )
    if attempt_id is not None:
        try:
            from core.storage import registration

            payload = dict(extra or {})
            payload.update({"id": account_id, "email": email})
            if chatgpt_session is not None:
                payload["chatgpt_session"] = chatgpt_session
            result = recovered_core
            if result is None:
                result = registration.persist_core_account(
                    int(attempt_id),
                    access_token=access_token,
                    account=payload,
                    run_id=getattr(service._THREAD_CTX, "run_id", None),
                    job_id=getattr(service._THREAD_CTX, "job_id", None),
                    execution_id=getattr(service._THREAD_CTX, "execution_id", None),
                )
            account_id = int(result.get("account_id") or account_id)
            # The account is now durable; any remaining work is explicitly
            # post-processing and can be recovered without re-registering.
            try:
                registration.advance_checkpoint(
                    int(attempt_id),
                    "postprocessing",
                    run_id=getattr(service._THREAD_CTX, "run_id", None),
                    job_id=getattr(service._THREAD_CTX, "job_id", None),
                    execution_id=getattr(service._THREAD_CTX, "execution_id", None),
                    message="核心账号已持久化，进入独立后处理",
                )
            except Exception:
                logger.exception("[Job %s] 标记后处理 checkpoint 失败", getattr(service._THREAD_CTX, "job_id", None))
        except Exception:
            logger.exception("[Job %s] 核心账号已写入兼容表，但 Attempt 核心持久化失败", getattr(service._THREAD_CTX, "job_id", None))
    service.report_registered_account(account_id)
    return account_id


def recover_registration_attempts(*, limit: int = 100) -> list[dict]:
    """Recover interrupted Runs and return storage-neutral decisions.

    This is intentionally an adapter boundary: it does not mutate leases or
    create jobs.  Callers can schedule the returned action on the same Attempt.
    """
    from core.storage import registration

    # 启动时上一进程的 worker 已全部死亡：把残留 running Run 一律收口，
    # 再走原有的 interrupted 恢复；运行期不再按心跳清扫，避免误杀等码任务。
    registration.recover_stale_runs(stale_seconds=0)
    registration.recover_interrupted_runs()
    decisions = []
    for attempt in registration.list_attempts(limit=limit):
        snapshot = {
            "checkpoint": attempt.get("checkpoint"),
            "remote_identity_state": attempt.get("remote_identity_state"),
            "remote_account_state": attempt.get("remote_account_state"),
            "local_account_state": attempt.get("local_account_state"),
            "target_status": attempt.get("target_status"),
            "email_resume_capability": (attempt.get("data") or {}).get("email_resume_capability", "manual_only"),
            "has_password": bool((attempt.get("data") or {}).get("has_password")),
            "has_access_token": bool((attempt.get("data") or {}).get("has_access_token")),
            "account_id": attempt.get("account_id"),
            "active_execution": bool(attempt.get("active_execution_id")),
        }
        decisions.append({"attempt": attempt, "decision": decide_recovery(snapshot).as_dict()})
    return decisions
