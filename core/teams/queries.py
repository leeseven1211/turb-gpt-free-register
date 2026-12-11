"""候选账号的分类和响应。"""
from __future__ import annotations

import hashlib
import json

from core.storage.teams import candidates as storage
from core.storage.teams.candidates import account_refs as account_refs
from core.storage.teams.reads import get_account_states
from core.teams.domain import classify


def _candidate(state):
    category, reason = classify(state)
    return {
        "account": {"id": str(state["id"]), "email": state.get("email"),
                    "archived": bool(state.get("archived"))},
        "category": category, "auth_capability": state.get("auth_capability", "unknown"),
        "has_access_token": bool(state.get("has_access_token")),
        "has_password": bool(state.get("has_password")), "totp_enabled": bool(state.get("totp_enabled")),
        "email_status": state.get("email_status") or "unmarked",
        "other_teams": [{**team, "id": str(team["id"])} for team in state.get("other_teams") or []],
        "disabled": category in {"unavailable", "another_team", "missing_auth"}, "reason_code": reason,
    }


def candidates(team_id, query, *, conn):
    page, size = query.get("page", 1), query.get("page_size", 20)
    ids, total = storage.candidate_page(query, page=page, page_size=size, conn=conn)
    states = get_account_states(team_id, ids, conn=conn)
    items = [_candidate(states[account_id]) for account_id in ids]
    revision = hashlib.sha256(json.dumps([total, items], sort_keys=True, default=str).encode()).hexdigest()[:24]
    result = {"items": items, "total": total, "page": page, "page_size": size, "revision": revision}
    if query.get("include_facets"):
        result["facets"] = {}
    return result


def resolve(team_id, values, *, conn):
    normalized = [value.strip() for value in values]
    # 邮箱大小写与现有账号规范一致，数量按规范化输入计算。
    unique = list(dict.fromkeys(value if value.isascii() and value.isdecimal() else value.casefold()
                                for value in normalized))
    ids = [int(value) for value in unique if value.isascii() and value.isdecimal()]
    emails = [value for value in unique if not (value.isascii() and value.isdecimal())]
    rows = storage.find_candidate_accounts(ids, emails, conn=conn)
    states = get_account_states(team_id, [row["id"] for row in rows], conn=conn)
    by_id = {str(row["id"]): row["id"] for row in rows}
    by_email = {}
    for row in rows:
        by_email.setdefault(str(row.get("email") or "").strip().casefold(), []).append(row["id"])
    items = []
    for value in unique:
        matches = ([by_id[value]] if value in by_id else []) if value.isascii() and value.isdecimal() else by_email.get(value, [])
        items.append({
            "input": value, "match_status": "not_found" if not matches else ("matched" if len(matches) == 1 else "ambiguous"),
            "candidates": [_candidate(states[account_id]) for account_id in matches],
            "reason_code": "account_not_found" if not matches else None,
        })
    return {"requested_count": len(values), "unique_count": len(unique),
            "duplicate_count": len(values) - len(unique), "items": items}
