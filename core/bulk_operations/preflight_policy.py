"""套餐预检 v1 的有限资格契约；不加载驱动、部署能力或实时配置。"""
from __future__ import annotations

from datetime import datetime, timezone
from collections.abc import Mapping

from core.accounts.plans.submission import PLAN_CHECK_RULES as RULES
from core.accounts.plans.submission import bulk_eligibility as plan_check_result
from core.storage.operations import bulk_preflight


PLAN_CHECK_POLICY = "plan_check_db_v1"
REGISTRATION_TYPES = ("registration", "registration_resume")
REGISTRATION_STATUSES = ("pending", "queued", "running", "stopping", "cancelling", "settling", "waiting", "debug_paused")
# Python str.strip 的完整空白集；SQL不能用默认BTRIM替代它。
PYTHON_WHITESPACE = "\t\n\v\f\r\x1c\x1d\x1e\x1f \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"


def effective_settings(settings):
    """保留旧preflight_many一层config_snapshot包装约定。"""
    value = settings.get("config_snapshot", settings) or {}
    return dict(value) if isinstance(value, Mapping) else {}


def sql_result_cases(facts):
    """只接受服务器固定表达式；顺序、状态和错误码与Python规则共享。"""
    return bulk_preflight.sql_result_cases(facts, RULES)


def prepare_plan_check(targets, *, settings, conn, account_table, run_table, job_table, active_statuses):
    """旧分页回调的数据库资格材料，供显式回退和领域适配器共用。"""
    def identity(target):
        return int(target.get("account_id") or target.get("entity_id") or target.get("target_id") or 0)

    ids = sorted({identity(target) for target in targets if identity(target) > 0})
    accounts, active, jobs = bulk_preflight.plan_check_facts(
        conn, ids, account_table=account_table, run_table=run_table, job_table=job_table,
        active_statuses=active_statuses, registration_types=REGISTRATION_TYPES,
        registration_statuses=REGISTRATION_STATUSES)
    busy_accounts = {int(row.get("account_id") or 0) for row in jobs}
    busy_emails = {str(row.get("email") or "").strip().lower() for row in jobs}
    result = []
    for target in targets:
        account_id = identity(target)
        account = accounts.get(account_id)
        busy = account_id in busy_accounts or str((account or {}).get("email") or "").strip().lower() in busy_emails
        result.append({"target": dict(target), "account": account,
                       **plan_check_result(account, blocker_run_id=active.get(account_id), registration_busy=busy, settings=settings)})
    return result


def plan_check_receipts(targets, **kwargs):
    checked_at = datetime.now(timezone.utc).isoformat()
    return [{"target_id": item["target"].get("id") or item["target"].get("target_id"),
             "status": item["disposition"], "reason_code": item["reason_code"],
             "blocker_run_id": item["blocker_run_id"], "checked_at": checked_at}
            for item in prepare_plan_check(targets, **kwargs)]
