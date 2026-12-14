"""套餐预检 v1 的有限资格契约；不加载驱动、部署能力或实时配置。"""
from __future__ import annotations

from collections.abc import Mapping

from core.accounts.plans.submission import PLAN_CHECK_RULES as RULES
from core.accounts.plans.submission import bulk_eligibility as plan_check_result


PLAN_CHECK_POLICY = "plan_check_db_v1"
REGISTRATION_TYPES = ("registration", "registration_resume")
REGISTRATION_STATUSES = ("pending", "queued", "running", "stopping", "cancelling", "settling", "waiting", "debug_paused")
# Python str.strip 的完整空白集；SQL不能用默认BTRIM替代它。
PYTHON_WHITESPACE = "\t\n\v\f\r\x1c\x1d\x1e\x1f \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"


def effective_settings(settings):
    """保留旧preflight_many一层config_snapshot包装约定。"""
    value = settings.get("config_snapshot", settings) or {}
    return dict(value) if isinstance(value, Mapping) else {}
