"""代理原资源CAS的有限真实权限夹具；角色只作用于隔离测试schema。"""
from contextlib import contextmanager
import psycopg
from psycopg import sql
from unittest.mock import patch
from core.storage import postgres
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def create_restricted_role(role):
    schema = require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(sql.Identifier(role)))
        cur.execute(sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(sql.Identifier(schema), sql.Identifier(role)))
        cur.execute(sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA {} TO {}").format(sql.Identifier(schema), sql.Identifier(role)))
        cur.execute(sql.SQL("GRANT UPDATE ON {}.operation_settlement_cleanup TO {}").format(sql.Identifier(schema), sql.Identifier(role)))
        for table in ("operation_execution_permits", "operation_runs", "operation_tasks"):
            cur.execute(sql.SQL("GRANT UPDATE ON {}.{} TO {}").format(sql.Identifier(schema), sql.Identifier(table), sql.Identifier(role)))
        cur.execute(sql.SQL("GRANT UPDATE(provider) ON {}.operation_resources TO {}").format(sql.Identifier(schema), sql.Identifier(role)))
        cur.execute(sql.SQL("GRANT UPDATE(provider) ON {}.proxy_leases TO {}").format(sql.Identifier(schema), sql.Identifier(role)))


def drop_restricted_role(role):
    schema = require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA {} FROM {}").format(sql.Identifier(schema), sql.Identifier(role)))
        cur.execute(sql.SQL("REVOKE ALL ON SCHEMA {} FROM {}").format(sql.Identifier(schema), sql.Identifier(role)))
        cur.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(role)))


@contextmanager
def denied_resource_writes(role, sqlstates):
    require_isolated()
    original = common._connect

    @contextmanager
    def denied():
        try:
            with original() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(role)))
                yield conn
        except psycopg.Error as exc:
            sqlstates.append(exc.sqlstate)
            raise

    with patch.object(common, "_connect", side_effect=denied):
        yield


def role_creation_available():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT rolsuper OR rolcreaterole FROM pg_roles WHERE rolname=current_user")
        return cur.fetchone()[0]


def create_permit_only_role(role):
    schema = require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(sql.Identifier(role)))
        cur.execute(sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(sql.Identifier(schema), sql.Identifier(role)))
        cur.execute(sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA {} TO {}").format(sql.Identifier(schema), sql.Identifier(role)))
        cur.execute(sql.SQL("GRANT UPDATE ON {}.operation_execution_permits TO {}").format(sql.Identifier(schema), sql.Identifier(role)))
