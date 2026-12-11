"""首跑、重跑与续跑进入注册驱动前准备原邮箱和身份。"""

from core.registration.job_state import RegistrationJob


def prepare_identity(job: RegistrationJob) -> None:
    from core.registration import service

    current, job_id, batch_id = job.current, job.job_id, job.batch_id
    log_logger = job.logger
    is_retry_job = job.is_retry_job
    is_registration_retry = (
        is_retry_job
        and str(current.get("job_type") or "") == "registration"
    )
    root_email = ""
    child_email = ""
    reuses_original_email = False
    try:
        registration_root_id = int(current.get("root_job_id") or current.get("id") or job_id)
    except (TypeError, ValueError):
        registration_root_id = int(job_id)
    registration_acquisition_id = service._registration_acquisition_id_for_root(registration_root_id)
    if is_registration_retry:
        root_job_id = int(current.get("root_job_id") or current.get("id") or job_id)
        root_job = current if root_job_id == job_id else service.db.get_job(root_job_id)
        if not root_job:
            raise RuntimeError("重跑任务的根任务不存在，不能确认原邮箱来源或邮箱")
        try:
            from core.email.provider import validate_email_source

            root_source = validate_email_source(str(root_job.get("email_source") or ""))
            child_source = validate_email_source(str(current.get("email_source") or ""))
        except ValueError:
            raise RuntimeError("重跑任务的原邮箱来源不明确，不能切换来源或邮箱")
        if child_source != root_source:
            raise RuntimeError("重跑任务邮箱来源与根任务不一致，不能切换来源或邮箱")
        root_email = str(root_job.get("email") or "").strip()
        child_email = str(current.get("email") or "").strip()
        if root_email and child_email and root_email.casefold() != child_email.casefold():
            raise RuntimeError("重跑任务邮箱与根任务不一致，不能切换来源或邮箱")
        job.selected_source = root_source
        reuses_original_email = bool(root_email or child_email)
    else:
        job.selected_source = str(current.get("email_source") or "").strip()
        try:
            from core.email.provider import validate_email_source

            job.selected_source = validate_email_source(job.selected_source)
        except ValueError:
            # 兼容改造前已经存在的多来源历史任务；新任务 API 不再允许这种值。
            from core.email.provider import parse_email_sources

            job.selected_source = parse_email_sources(job.selected_source)[0]
    from core.browser.roxy.profile_binding import account_profile_id
    account_profile_id(service._account_for_job(current))
    if str(current.get("job_type") or "") == "registration_resume":
        resume_account = service._enrich_account_registration_state(service._account_for_job(current))
        job.email = str((resume_account or {}).get("email") or current.get("email") or "").strip()
        account_profile_id(resume_account)
        job.existing_password = service._pending_registration_password(resume_account)
        if resume_account is None:
            job.existing_password = service._private_registration_resume_password(current)
        job.existing_totp_secret = str((resume_account or {}).get("totp_secret") or "").strip()
        if not job.email or not job.existing_password:
            raise RuntimeError("待邮箱验证账号缺少邮箱或已保存账号密码，无法继续验证")
        from core.email.provider import require_email_resource_usable
        require_email_resource_usable(job.email, source=job.selected_source)
        if job.selected_source == "remail":
            # registration_resume 也必须恢复根任务的原领取意图；否则
            # wait_for_otp 会在重启后失去 service token，不能按邮箱猜测新订单。
            service._restore_remail_registration_resume_context(
                email=job.email,
                registration_root_id=registration_root_id,
                acquisition_id=registration_acquisition_id,
            )
        from core.registration.profile_utils import generate_random_birthday

        job.name = service._random_display_name()
        job.birthday = generate_random_birthday()
        service._persist_job_progress(
            job_id,
            "email",
            state="success",
            detail="已复用原任务邮箱和保存的账号密码",
        )
        log_logger.info("[Job %s] 继续验证已保存账号：account_id=%s", job_id, (resume_account or {}).get("id"))
    elif reuses_original_email:
        job.email = child_email or root_email
        if not job.email:
            raise RuntimeError("重跑任务缺少原注册邮箱，不能改用其他邮箱")
        from core.registration.profile_utils import generate_random_birthday
        if job.selected_source == "remail":
            # Remail 重跑只能按根任务稳定 acquisition_id 恢复原意图；
            # 不按同邮箱搜索最新订单，也不在原意图缺失时新下单。
            from core.email.remail.order_coordinator import RemailOrderCoordinator
            from core.storage.email import remail_orders

            intent = remail_orders.get_intent(registration_acquisition_id, private=True)
            if not intent:
                raise RuntimeError("重跑任务缺少原 Remail 领取意图，不能按邮箱猜测订单或重新下单")
            if (
                str(intent.get("owner_kind") or "") != "registration_root"
                or str(intent.get("owner_id") or "") != str(registration_root_id)
                or str(intent.get("acquisition_id") or "") != str(registration_acquisition_id)
            ):
                raise RuntimeError("原 Remail 领取意图与注册根任务不匹配，不能继续")
            coordinator = RemailOrderCoordinator()
            durable_account = coordinator._account_from_intent(intent)
            if not durable_account and str(intent.get("supplier_identity_ref") or "") != coordinator._supplier_ref():
                raise RuntimeError("原 Remail 订单供应商身份与当前配置不匹配，不能继续")
            from core.email.provider import restore_existing_remail_order
            account = restore_existing_remail_order(intent)
            if str(account.email or "").strip().casefold() != job.email.casefold():
                raise RuntimeError("原 Remail 订单邮箱与注册根任务不匹配，不能继续")
            job.email = account.email
        else:
            from core.email.provider import restore_email_context

            restore_email_context(
                job.email,
                source=job.selected_source,
                purpose="registration_retry",
            )
        job.name = service._random_display_name()
        job.birthday = generate_random_birthday()
        service._persist_job_progress(
            job_id,
            "email",
            state="success",
            detail="已复用原任务邮箱，不会改领新邮箱",
        )
    else:
        from core.email.derivation import use_policy

        frozen_policy = service.registration_options_for_job(current).get("email_derivation", {"enabled": False})
        with use_policy(frozen_policy):
            acquisition = {
                "owner_kind": "registration_root", "owner_id": registration_root_id,
                "acquisition_id": registration_acquisition_id,
            }
            job.email, job.name, job.birthday = service._prepare_registration_args(
                job.selected_source, batch_id=batch_id, job_id=job_id, **acquisition,
            )
    from core.email.provider import remember_email_source

    remember_email_source(job.email, job.selected_source)
    service.bind_registration_email(
        job.email,
        email_source=job.selected_source,
        root_job_id=int(current.get("root_job_id") or job_id),
    )
    service.db.update_job(job_id, email=job.email)
    if reuses_original_email and not job.existing_password:
        attempt_id = getattr(service._THREAD_CTX, "attempt_id", None)
        if attempt_id is not None:
            from core.storage import registration
            private_resume = registration.get_private_resume_context(int(attempt_id), email=job.email)
            job.existing_password = str(private_resume.get("password") or "").strip()
    if not job.existing_password:
        if not reuses_original_email:
            service._persist_job_progress(job_id, "email", state="success", detail=f"已从 {job.selected_source} 领取邮箱")
    service.check_stop_requested()
