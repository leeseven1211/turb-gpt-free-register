"""旧任务恢复与动作的有限领域入口，保留历史函数替换接缝。"""
from core.storage import db_legacy


def get_account(account_id):
    return db_legacy.get_account(account_id)


def account_is_deactivated(account):
    return db_legacy.account_is_deactivated(account)


def get_job(job_id):
    return db_legacy.get_job(job_id)


def recover_interrupted_live_checks(*, excluded_account_ids=None):
    return db_legacy.recover_interrupted_live_checks(excluded_account_ids=excluded_account_ids)


def recover_interrupted_plan_checks(*, excluded_account_ids=None):
    return db_legacy.recover_interrupted_plan_checks(excluded_account_ids=excluded_account_ids)


def recover_interrupted_registration_jobs(*, excluded_account_ids=None, excluded_source_ids=None):
    return db_legacy.recover_interrupted_registration_jobs(
        excluded_account_ids=excluded_account_ids, excluded_source_ids=excluded_source_ids)


def backfill_account_registration_proxy_context(*, limit=None, deadline=None, cancelled=None):
    values = {}
    if limit is not None:
        values['limit'] = limit
    if deadline is not None:
        values['deadline'] = deadline
    if cancelled is not None:
        values['cancelled'] = cancelled
    return db_legacy.backfill_account_registration_proxy_context(**values)


def backfill_account_registration_proxy_context_page(*, after_id, limit, deadline=None, cancelled=None):
    return db_legacy.backfill_account_registration_proxy_context_page(
        after_id=after_id, limit=limit, deadline=deadline, cancelled=cancelled)
