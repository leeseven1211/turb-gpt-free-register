"""Team 预览基准的隔离建数、行数核验和只读 SQL 审计。"""
import hashlib
import re
import statistics
from math import ceil
import time
from contextlib import contextmanager
from unittest.mock import patch

from .isolation import require_isolated


def _seed(size):
    require_isolated()
    from core.storage import postgres, records
    from core.storage.teams import schema
    from core.storage.orm.record_entities import AccountIdentity
    from core.storage.orm.team_entities import TeamMember, TeamWorkspace
    from core.storage.orm.session import orm_session
    from sqlalchemy import Text, cast, column, func, insert, literal, select
    from sqlalchemy.dialects.postgresql import JSONB

    records.init()
    print("合成基准：账号表初始化完成。", flush=True)
    schema.init()
    print("合成基准：Team 表初始化完成。", flush=True)
    with postgres.connect() as conn, conn.cursor() as cur, orm_session(conn) as session:
        series = func.generate_series(1, size + 1).table_valued(column("n")).render_derived()
        fields = ("id", "email", "created_at", "updated_at", "archived", "email_source", "data")
        source = select(series.c.n, literal("team-preview-") + cast(series.c.n, Text) + "@example.test",
                        literal("2026-11-27T00:00:00"), literal("2026-11-27T00:00:00"),
                        literal(False), literal("synthetic"), literal({}, type_=JSONB))
        session.execute(insert(AccountIdentity).from_select(fields, source))
        session.execute(insert(TeamWorkspace).values(id=1, workspace_id="synthetic-preview-workspace",
            manager_account_id=1, name="合成基准 Team", role="owner", purchased_seats=size + 1,
            confirmed_member_count=1, pending_invite_count=0, members_complete=True,
            invitations_complete=True, last_sync_status="success", snapshot_sequence=1,
            members_synced_at=func.now(), invitations_synced_at=func.now(), last_synced_at=func.now()))
        session.execute(insert(TeamMember).values(team_id=1, identity_key="account:1",
            remote_user_id="synthetic-manager", email="team-preview-1@example.test", account_id=1,
            role="owner", membership_state="joined", last_verified_at=func.now()))
        for table in ("registered_accounts", "team_workspaces", "team_members", "team_invitations", "team_account_ownership"):
            cur.execute("ANALYZE " + postgres.qualified(table))
    return [str(value) for value in range(2, size + 2)]

def _business_counts():
    require_isolated()
    from core.storage import postgres

    from core.storage.orm.session import orm_session
    from core.storage.orm.record_entities import AccountIdentity
    from core.storage.orm.team_entities import (TeamWorkspace, TeamMember, TeamInvitation, TeamJoinRequest, TeamJoinItem,
                                                 TeamOutbox, TeamOwnership, TeamReceipt)
    from core.storage.orm.domain_entities import TeamAuthContext
    from sqlalchemy import func, select
    models = {"registered_accounts": AccountIdentity, "team_workspaces": TeamWorkspace, "team_members": TeamMember,
              "team_invitations": TeamInvitation, "team_join_requests": TeamJoinRequest,
              "team_join_request_items": TeamJoinItem, "team_outbox": TeamOutbox, "team_account_ownership": TeamOwnership,
              "team_auth_contexts": TeamAuthContext, "team_request_receipts": TeamReceipt}
    counts = {}
    with postgres.connect() as conn, orm_session(conn) as session:
        for name, model in models.items():
            # 目录探针继续兼容历史 schema 中尚未建立的可选表。
            if session.execute(select(func.to_regclass(postgres.qualified(name)))).scalar() is not None:
                counts[name] = int(session.scalar(select(func.count()).select_from(model)))
    return counts

@contextmanager
def read_statement_audit(*, profile=False):
    """记录真实 SQL，要求每个读事务先声明 READ ONLY，禁止写入或隐式初始化。"""
    import psycopg

    original = psycopg.Cursor.execute
    state = {"queries": 0, "read_only_transactions": 0, "external_boundary_calls": 0}
    statements = {}

    def execute(cursor, query, params=None, **kwargs):
        text = " ".join(str(query).strip().split()).upper()
        if text.startswith("SET TRANSACTION "):
            if "READ ONLY" not in text:
                raise AssertionError("预览事务没有声明 READ ONLY。")
            state["read_only_transactions"] += 1
        elif not (text.startswith("SELECT ") or text.startswith("WITH ")):
            raise AssertionError("预览出现非只读 SQL。")
        if re.search(r"\b(INSERT|UPDATE|DELETE|MERGE|CREATE|ALTER|DROP|TRUNCATE|CALL|COPY)\b", text):
            raise AssertionError("预览 SQL 包含写入、锁定或迁移语句。")
        state["queries"] += 1
        if not profile:
            return original(cursor, query, params, **kwargs)
        started = time.perf_counter()
        try:
            return original(cursor, query, params, **kwargs)
        finally:
            elapsed = (time.perf_counter() - started) * 1000
            statement = statements.setdefault(str(query), {"sql": str(query), "samples_ms": [], "params": params})
            statement["samples_ms"].append(elapsed)

    from core.storage import records
    from core.storage.teams import schema
    def unexpected_mutation(*args, **kwargs):
        raise AssertionError("本地预览不得初始化存储或创建任务。")
    with patch.object(psycopg.Cursor, "execute", execute), \
            patch.object(records, "init", unexpected_mutation), \
            patch.object(schema, "init", unexpected_mutation):
        yield state
    if profile:
        state.update(_profile(statements))


def _explain_hotspot(hotspot):
    from core.storage import postgres
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute("SET LOCAL statement_timeout='120s'")
        cur.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + hotspot["sql"], hotspot["params"])
        return _plan_metrics(cur.fetchone()[0])


def _plan_metrics(value):
    """只返回计划节点和计量，不把表达式、列名或查询文本交给工具。"""
    if isinstance(value, list):
        return [_plan_metrics(item) for item in value if isinstance(item, (dict, list, int, float, bool))]
    if isinstance(value, dict):
        labels = {"Node Type", "Join Type", "Strategy", "Parent Relationship"}
        return {key: _plan_metrics(item) for key, item in value.items()
                if isinstance(item, (dict, list, int, float, bool)) or key in labels}
    return value


def _profile(statements):
    ranked = sorted(statements.values(), key=lambda item: statistics.median(item["samples_ms"]), reverse=True)
    summaries = []
    for item in ranked:
        values = sorted(item["samples_ms"])
        summaries.append({
            "statement_id": hashlib.sha256(item["sql"].encode()).hexdigest(),
            "command": item["sql"].strip().split(maxsplit=1)[0].upper(),
            "p50_ms": round(statistics.median(values), 3),
            "p95_ms": round(values[max(0, ceil(len(values) * .95) - 1)], 3),
            "min_ms": round(min(values), 3), "max_ms": round(max(values), 3),
        })
    hotspot = next((item for item in ranked if not item["sql"].strip().upper().startswith("SET ")), None)
    return {"sql_profile": summaries,
            "hotspot_explain": _explain_hotspot(hotspot) if hotspot is not None else None}


def seed_accounts(size):
    return _seed(size)


def business_counts():
    return _business_counts()
