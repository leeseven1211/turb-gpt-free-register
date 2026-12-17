"""已绑定账号的注册设备快照、驱动来源及长期档案。"""
import logging

logger = logging.getLogger(__name__)


def persist_registration_capture(session, email, capture_account_id, snapshot, _driver_name):
    if snapshot.get("capture_kind") == "registration" and snapshot.get("operation") == "registration":
        try:
            from core.registration.service import registration_fact_context
            from core.storage.accounts.registration_provenance import fill_pending_registration_driver

            facts = registration_fact_context()
            if all(facts.get(key) for key in ("attempt_id", "run_id", "execution_id", "job_id")):
                session._registration_driver_persistence = fill_pending_registration_driver(
                    capture_account_id, email, _driver_name,
                    attempt_id=facts["attempt_id"], run_id=facts["run_id"],
                    execution_id=facts["execution_id"], job_id=facts["job_id"],
                )
        except Exception as provenance_error:
            logger.warning("注册驱动来源保存失败：type=%s", type(provenance_error).__name__)
    try:
        from core.accounts.device_capture import persist_captured_snapshot

        session._device_capture_persistence = persist_captured_snapshot(
            capture_account_id, email, snapshot,
        )
    except Exception as capture_error:
        # Capture cannot change the registration result, retry or mailbox ownership.
        logger.warning("注册设备快照保存失败：type=%s", type(capture_error).__name__)
    # 统一投影同源注册设备事实写入长期档案，严格按快照事实区分 birth 与 operational。
    try:
        from core.registration.device_profile_capture import persist_registration_device_profile

        session._registration_profile_persistence = persist_registration_device_profile(
            capture_account_id,
            email,
            snapshot,
            driver_name=_driver_name,
            salvaged=bool(getattr(session, "_salvaged_registration", False)),
        )
    except Exception as profile_error:
        # 画像保存属于外围收尾，失败不能替换注册结果。
        logger.warning("注册设备画像保存失败：type=%s", type(profile_error).__name__)


def cache_native_registration_session(account_id, email, result, session, driver_name):
    if driver_name == "sentinel_rs" and account_id is not None and isinstance(result.get("native_postprocess"), dict):
        from core.kernels.rust.sentinel_rs.registration_postprocess import persist_native_session_cache

        persist_native_session_cache(
            int(account_id),
            email,
            result["native_postprocess"],
            result["session_info"],
            result.get("device_snapshot") or getattr(session, "_registration_device_snapshot", None),
        )


def close_registration_contexts(postprocess_session, reg_ctx):
    for target in (postprocess_session, reg_ctx if reg_ctx is not postprocess_session else None):
        close = getattr(target, "close", None)
        if callable(close):
            try:
                close()
            except Exception as exc:
                logger.warning("开源protocol-2 会话收口失败：%s", type(exc).__name__)
