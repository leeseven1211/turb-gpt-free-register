"""Sub2API 补传任务的表名、状态和行投影。"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from core.storage import postgres


ACTIVE = ("queued", "running", "waiting", "cancelling", "settling", "stopping")

def _table():
    return postgres.qualified("sub2api_sync_jobs")

def credential_generation(auth_json):
    """内容摘要只用于比较凭证代际，原始凭证不写入补传表。"""
    return hashlib.sha256(
        json.dumps(auth_json, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def _public(row):
    if row is None:
        return None
    item = dict(row)
    due = item.get("next_attempt_at")
    item["retry_in_seconds"] = max(0, (due - datetime.now(timezone.utc)).total_seconds()) if due else 0
    for name, value in item.items():
        if isinstance(value, datetime):
            item[name] = value.isoformat()
    return item

def _cancelled_replacement(row):
    return row["status"] == "cancelled" and row["trigger"] == "replacement"
