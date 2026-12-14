"""可随部署载荷发送的独立只读存储探针；不依赖新版本模块。"""
from __future__ import annotations
import hashlib
import json
import os
import sys
from pathlib import Path

def connected_identity(domain):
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
            raise RuntimeError("diagnostic_migration_database_identity_missing")
        facts = [domain.domain_id, row[0], row[3], server]
        return hashlib.sha256(json.dumps(facts).encode()).hexdigest()


def local_idle(domain):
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


def service_facts(stage, expected):
    """兼容旧 checkout：仅从现役模块取得存储域，探针实现随载荷传递。"""
    from config.env_loader import ensure_loaded
    from core.storage.operations.permits import _settlement_domain
    ensure_loaded()
    domain = _settlement_domain()
    if not domain.database_url:
        raise RuntimeError("diagnostic_migration_database_missing")
    identity = connected_identity(domain)
    if stage == "domain":
        return {"domain": identity}
    if identity != expected:
        raise SystemExit(3)
    if stage == "idle":
        return local_idle(domain)
    return None


def oracle_probe(expected):
    sys.path.insert(0, str(Path.cwd()))
    from config.env_loader import ensure_loaded
    from core.storage import postgres
    from core.storage.operations.permits import _settlement_domain
    from psycopg import sql
    ensure_loaded()
    domain = _settlement_domain()
    if not domain.database_url:
        raise SystemExit(2)
    with postgres.connect_dedicated(domain.database_url) as conn:
        row = conn.execute("SELECT current_database(), inet_server_addr()::text, inet_server_port(), "
                           "(SELECT oid FROM pg_database WHERE datname=current_database())").fetchone()
        server = (row[1], row[2]) if row[1] else (conn.info.host, conn.info.port)
        if not row[0] or not all(server):
            raise SystemExit(2)
        identity = hashlib.sha256(json.dumps([domain.domain_id, row[0], row[3], server]).encode()).hexdigest()
        if not expected:
            print(json.dumps(identity))
            raise SystemExit(0)
        if expected != identity:
            raise SystemExit(3)
        states = ["running", "waiting", "stopping", "cancelling", "settling"]
        result = {}
        conn.execute("BEGIN READ ONLY")
        conn.execute("SET LOCAL statement_timeout='15s'")
        if os.environ.get("_TURB_DEPLOY_WORKER_PID"):
            recorded = conn.execute(sql.SQL("SELECT pid, process_start FROM {} WHERE instance_id=%s").format(
                sql.Identifier(domain.permit_schema, "runtime_workers")), (os.getenv("TURB_INSTANCE_ID") or "default",)).fetchone()
            if not recorded or (str(recorded[0]), recorded[1]) != (
                os.environ["_TURB_DEPLOY_WORKER_PID"], os.environ["_TURB_DEPLOY_WORKER_START"]
            ):
                raise SystemExit(4)
        for table in ("registration_jobs", "registration_runs", "operation_tasks", "operation_runs"):
            schema = domain.permit_schema if table.startswith("registration_") else domain.operation_schema
            rows = conn.execute(sql.SQL("SELECT status,count(*) FROM {} WHERE status=ANY(%s) GROUP BY status")
                                .format(sql.Identifier(schema, table)), (states,)).fetchall()
            result[table] = dict(rows)
        for key, schema, table, where in (
            ("permits", domain.permit_schema, "operation_execution_permits", "released_at IS NULL"),
            ("leases", domain.operation_schema, "account_operation_leases", "expires_at>now()"),
            ("resources", domain.operation_schema, "operation_resources", "released_at IS NULL"),
        ):
            result[key] = conn.execute(sql.SQL("SELECT count(*) FROM {} WHERE " + where)
                                       .format(sql.Identifier(schema, table))).fetchone()[0]
        print(json.dumps(result))


if __name__ == "__main__":
    oracle_probe(sys.argv[1])
