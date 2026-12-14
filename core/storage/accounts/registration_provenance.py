"""Fill missing pending-account origin from the current managed registration."""
from __future__ import annotations

import json

from psycopg.rows import dict_row

from core.storage import postgres as pg, records, registration
from sqlalchemy import select
from core.storage.orm.domain_entities import entity_dict
from core.storage.orm.registration_entities import RegistrationFact, RegistrationRun
from core.storage.orm.session import orm_session


def _object(value) -> dict:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except ValueError:
            pass
    return {}


def fill_pending_registration_driver(
    account_id: int, email: str, driver: str, *,
    attempt_id: int, run_id: int, execution_id: str, job_id: int,
) -> dict:
    """Attribute only a confirmed pending account bound to this running new signup."""
    def unchanged(reason):
        return {"updated": False, "reason": reason}

    if (any(type(value) is not int or value <= 0 for value in
            (account_id, attempt_id, run_id, job_id))
            or not isinstance(execution_id, str) or not execution_id.strip()
            or not isinstance(driver, str) or not driver.strip()
            or not isinstance(email, str) or not email.strip()):
        return unchanged("execution_context_missing")
    normalized_email = email.strip().casefold()
    from config.registration_drivers import normalize_registration_driver

    actual_driver = normalize_registration_driver(driver)
    if actual_driver not in {"protocol_oss_2", "sentinel_rs"}:
        return unchanged("driver_source_invalid")
    registration.init()
    records.init()
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        with orm_session(conn) as session:
            entity = session.scalar(select(RegistrationFact).where(RegistrationFact.id == attempt_id).with_for_update())
            attempt = entity_dict(entity) if entity is not None else {}
        if (not attempt
                or str(attempt.get("email_snapshot") or attempt.get("email") or "").strip().casefold()
                != normalized_email):
            return unchanged("account_binding_mismatch")
        try:
            registration._require_current_execution(
                cur, attempt, run_id=run_id, execution_id=execution_id, email=email.strip(),
            )
        except ValueError:
            return unchanged("execution_mismatch")
        with orm_session(conn) as session:
            entity = session.scalar(select(RegistrationRun).where(RegistrationRun.id == run_id))
            run = entity_dict(entity) if entity is not None else {}
        if run.get("action_type") != "registration":
            return unchanged("not_new_registration")
        if run.get("job_id") != job_id or attempt.get("account_id") != account_id:
            return unchanged("account_binding_mismatch")
        private = _object(attempt.get("private_context"))
        if (attempt.get("remote_identity_state") != "confirmed"
                or private.get("password_state") != "confirmed"):
            return unchanged("creation_unconfirmed")
        job = records.get_row(records.JOBS, job_id, conn=conn) or {}
        if (job.get("attempt_id") != attempt_id
                or str(job.get("email") or "").strip().casefold() != normalized_email
                or job.get("job_type") != "registration"
                or job.get("execution_id") not in (None, "", execution_id)):
            return unchanged("account_binding_mismatch")
        frozen = _object(job.get("config_snapshot"))
        source_values = (attempt.get("driver"), frozen.get("registration_driver"))
        if any(value is not None and not isinstance(value, str) for value in source_values):
            return unchanged("source_conflict")
        sources = [value.strip() for value in source_values
                   if isinstance(value, str) and value.strip()]
        if not sources:
            return unchanged("driver_source_missing")
        if any(normalize_registration_driver(value) != actual_driver for value in sources):
            return unchanged("source_conflict")
        records.advisory_xact_lock(conn, f"registered-account:{normalized_email}")
        account = records.get_row(records.ACCOUNTS, account_id, conn=conn, for_update=True) or {}
        if str(account.get("email") or "").strip().casefold() != normalized_email:
            return unchanged("account_binding_mismatch")
        extra = _object(account.get("extra_json"))
        existing_values = (account.get("registration_driver"), extra.get("registration_driver"))
        if any(value is not None and not isinstance(value, str) for value in existing_values):
            return unchanged("source_conflict")
        existing = [value.strip() for value in existing_values
                    if isinstance(value, str) and value.strip()]
        if existing:
            return unchanged("source_conflict" if any(
                normalize_registration_driver(value) != actual_driver for value in existing
            ) else "already_recorded")
        if (str(account.get("access_token") or "").strip()
                or extra.get("registration_checkpoint") != "email_verification_pending"):
            return unchanged("not_pending_account")
        records.patch_row(records.ACCOUNTS, account_id, {
            "registration_driver": driver.strip(),
            "registration_driver_source": {
                "kind": "managed_registration_checkpoint", "attempt_id": attempt_id,
                "run_id": run_id, "job_id": job_id, "execution_id": execution_id,
            },
        }, conn=conn)
        return {"updated": True, "reason": "recorded"}
