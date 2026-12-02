"""在目标版本和服务环境内执行任务诊断发布迁移。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time


MIGRATIONS = {
    "v5": "migrate_operation_diagnostics.py",
    "v6": "migrate_operation_diagnostic_revisions.py",
    "indexes": "migrate_operation_diagnostic_indexes.py",
}


class MigrationError(RuntimeError):
    """仅包含允许进入部署回执的失败分类。"""


def _execute(root, role, stage, action, expected_domain, deadline, *, helper=None):
    interpreter, environment = role
    remaining = deadline - time.monotonic()
    label = f"diagnostic_migration_{stage}_{action}"
    if remaining <= 0:
        raise MigrationError(label + "_timeout")
    try:
        result = subprocess.run(
            [str(interpreter), "-I", "-B", str(helper or root / "tools/deploy_diagnostics.py"),
             stage, action, expected_domain],
            cwd=root, env=environment, capture_output=True, timeout=remaining,
        )
    except subprocess.TimeoutExpired:
        raise MigrationError(label + "_timeout") from None
    except OSError:
        raise MigrationError(label + "_failed") from None
    if result.returncode == 3 and stage == "idle":
        raise MigrationError("idle_role_domain_mismatch")
    if result.returncode:
        raise MigrationError(label + "_failed")
    try:
        report = json.loads(result.stdout)
    except (ValueError, UnicodeError):
        raise MigrationError(label + "_invalid_result") from None
    if not isinstance(report, dict):
        raise MigrationError(label + "_invalid_result")
    return report


def local_idle_facts(root: Path, roles: dict) -> dict:
    # 正在排空的旧 release 可能尚无迁移门禁。只从旧 release 载入存储实现。
    helper = Path(__file__).resolve()
    deadline = time.monotonic() + 25
    identity = _execute(root, roles["web"], "domain", "web", "", deadline, helper=helper).get("domain")
    if not isinstance(identity, str) or not re.fullmatch("[0-9a-f]{64}", identity):
        raise MigrationError("idle_domain_invalid")
    return _execute(root, roles["worker"], "idle", "worker", identity, deadline, helper=helper)


def _local_idle(domain):
    import os
    from core.storage import postgres
    from psycopg import sql
    from psycopg.rows import dict_row

    with postgres.connect_dedicated() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("BEGIN READ ONLY")
        cur.execute("SET LOCAL statement_timeout='4s'")
        cur.execute(sql.SQL("SELECT pid,release,extract(epoch FROM clock_timestamp()-heartbeat_at)::float AS age,status "
                            "FROM {} WHERE instance_id=%s").format(sql.Identifier(domain.permit_schema, "runtime_workers")),
                    (os.environ.get("TURB_INSTANCE_ID"),))
        worker = cur.fetchone()
        counts = worker["status"].get("counts") if worker and isinstance(worker["status"], dict) else None
        cur.execute(sql.SQL("SELECT count(*) AS n FROM {} WHERE released_at IS NULL")
                    .format(sql.Identifier(domain.permit_schema, "operation_execution_permits")))
        permits = cur.fetchone()["n"]
        cur.execute(sql.SQL("SELECT count(*) AS n FROM {} WHERE expires_at>now()")
                    .format(sql.Identifier(domain.operation_schema, "account_operation_leases")))
        return {"worker": {key: worker[key] for key in ("pid", "release", "age")} if worker else None,
                "counts": counts, "permits": permits, "leases": cur.fetchone()["n"]}


def migrate_release(root: Path, roles: dict, *, timeout: float) -> dict:
    """比较双角色的实际存储域，随后在 worker 环境按序应用、核验。"""
    schema_deadline = time.monotonic() + timeout
    domains = []
    for role in ("web", "worker"):
        report = _execute(root, roles[role], "domain", role, "", schema_deadline)
        domain = report.get("domain")
        if not isinstance(domain, str) or not re.fullmatch("[0-9a-f]{64}", domain):
            raise MigrationError("diagnostic_migration_domain_invalid")
        domains.append(domain)
    if domains[0] != domains[1]:
        raise MigrationError("diagnostic_migration_role_domain_mismatch")
    verified = {}
    for stage in MIGRATIONS:
        # 并发创建索引拥有单独的整段时限；启动和故障恢复保留自己的预算。
        deadline = time.monotonic() + timeout if stage == "indexes" else schema_deadline
        for action in ("apply", "verify"):
            report = _execute(root, roles["worker"], stage, action, domains[1], deadline)
            if report.get("ready") is not True:
                raise MigrationError(f"diagnostic_migration_{stage}_{action}_not_ready")
        verified[stage] = "verified"
    return verified


def _connected_identity(domain):
    """在只读连接上核实 libpq 实际选中的服务端、数据库和 Unix socket。"""
    from core.storage import postgres

    with postgres.connect_dedicated(domain.database_url) as conn:
        row = conn.execute(
            "SELECT current_database(), inet_server_addr()::text, inet_server_port(), "
            "(SELECT oid FROM pg_database WHERE datname=current_database())"
        ).fetchone()
        # Unix socket 的 inet_server_addr() 为 NULL，目录和端口由 libpq 实际连接报告。
        server = (row[1], row[2]) if row[1] else (conn.info.host, conn.info.port)
        if not row[0] or not all(server):
            raise MigrationError("diagnostic_migration_database_identity_missing")
        facts = [domain.domain_id, row[0], row[3], server]
        return hashlib.sha256(json.dumps(facts).encode()).hexdigest()


def _run_in_service_environment(root, stage, action, expected):
    # -I 排除部署 shell 的 PYTHONPATH；业务模块只从已选定的目标代码载入。
    sys.path.insert(0, str(root))
    from config.env_loader import ensure_loaded
    from core.storage.operations.permits import _settlement_domain

    ensure_loaded()
    domain = _settlement_domain()
    if not domain.database_url:
        raise MigrationError("diagnostic_migration_database_missing")
    identity = _connected_identity(domain)
    if stage == "domain":
        print(json.dumps({"domain": identity}))
        return
    if identity != expected:
        raise SystemExit(3)
    if stage == "idle":
        print(json.dumps(_local_idle(domain)))
        return
    if stage not in MIGRATIONS or action not in {"apply", "verify"}:
        raise MigrationError("diagnostic_migration_action_invalid")
    path = root / "tools" / "migrations" / MIGRATIONS[stage]
    sys.argv = [str(path), "--" + action]
    runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    _run_in_service_environment(Path.cwd(), *sys.argv[1:])
