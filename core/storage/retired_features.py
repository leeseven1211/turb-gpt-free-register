"""提炼和账号一键巡检的事务迁移及可恢复日志清理。

数据库迁移只保存待删路径，不在事务中删除文件；清单随提交生效，启动时逐个
删除，失败保留清单并阻止本次启动。它不保存被删除业务记录的副本。
"""
from __future__ import annotations

import os
from pathlib import Path
import hashlib
import json
import io
import re
import stat
import tempfile
import sys

from psycopg.rows import dict_row
from core.runtime.paths import legacy_log_roots, task_log_root
from core.storage import postgres

RETIRED_TASK_TYPES = ("extract_link", "account_inspection", "account_inspection_batch", "account_inspection_item")
CONFIG_PREFIXES = ("EXTRACT_LINK_", "ACCOUNT_INSPECTION_", "BROWSER_USE_", "SKYVERN_", "CLOAK_")
_LOG_CLEANUP = "retired_feature_log_cleanup"
_BOOTSTRAP_CLEANUP = "retired_feature_bootstrap_cleanup"
_TERMINAL = "'success','partial_success','failed','stopped','cancelled','interrupted','deactivated','unsupported','attention_required','skipped'"


def _q(schema: str, table: str) -> str:
    return f"{postgres.quote_identifier(schema)}.{postgres.quote_identifier(table)}"


def _in(column: str, temporary: str, key: str = "id") -> str:
    return f"{column} IN (SELECT {key} FROM pg_temp.{temporary})"


def _retired(column: str) -> str:
    return column + " IN ('extract_link','account_inspection','account_inspection_batch','account_inspection_item')"


from core.storage.retired_files import (
    _allowed_log_path,
    drain_pending_logs,
    _schedule_bootstrap_cleanup,
    _clean_bootstrap,
    drain_pending_files,
)


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()


from core.storage.retired_commands import _CleanupCommands
from core.storage.retired_relations import _CleanupRelations


class _Cleanup(_CleanupCommands, _CleanupRelations):
    def __init__(self, conn, operation_schema: str, legacy_schema: str):
        self.conn = conn
        self.operation_schema = operation_schema
        self.legacy_schema = legacy_schema
        self.record_schema = postgres.schema_name()
        with conn.cursor() as cur:
            cur.execute("SELECT table_schema,table_name,column_name FROM information_schema.columns "
                        "WHERE table_schema=ANY(%s)",
                        (list({operation_schema, legacy_schema, self.record_schema}),))
            self.columns = {}
            for row in cur.fetchall():
                self.columns.setdefault((row["table_schema"], row["table_name"]), set()).add(row["column_name"])

    def exists(self, table, schema=None):
        return (schema or self.operation_schema, table) in self.columns

    def has(self, table, column, schema=None):
        return column in self.columns.get((schema or self.operation_schema, table), ())

    def table(self, table, schema=None):
        return _q(schema or self.operation_schema, table)

    def run(self, sql, args=()):
        with self.conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall() if cur.description else []

    def match(self, table, pairs, *, schema=None, extra=()):
        terms = [f"{_in(postgres.quote_identifier(column), temporary, key)}"
                 for column, temporary, key in pairs if self.has(table, column, schema)]
        return " OR ".join([*terms, *extra]) or "FALSE"

    def capture(self, temporary, table, predicate="FALSE", *, schema=None, empty="id BIGINT"):
        self.run(f"DROP TABLE IF EXISTS pg_temp.{temporary}")
        if self.exists(table, schema):
            self.run(f"CREATE TEMP TABLE {temporary} ON COMMIT DROP AS "
                     f"SELECT * FROM {self.table(table, schema)} WHERE {predicate}")
        else:
            self.run(f"CREATE TEMP TABLE {temporary} ({empty}) ON COMMIT DROP")

    def delete(self, table, predicate, schema=None):
        if self.exists(table, schema):
            self.run(f"DELETE FROM {self.table(table, schema)} WHERE {predicate}")

    def refuse_active(self, table, predicate, *, schema=None):
        if self.has(table, "status", schema):
            found = self.run(f"SELECT 1 FROM {self.table(table, schema)} WHERE ({predicate}) "
                             f"AND COALESCE(status,'') NOT IN ({_TERMINAL}) LIMIT 1")
            if found:
                raise RuntimeError("retired_features_active: 移除模块仍有非终态任务，须先排空")

    def logs(self):
        sources = (("operation_runs", self.operation_schema, "retired_runs"),
                   ("account_action_tasks", self.legacy_schema, "retired_legacy_tasks"))
        candidates = {}
        for table, schema, retired in sources:
            if not self.has(table, "log_file", schema):
                continue
            rows = self.run(f"SELECT DISTINCT log_file FROM {self.table(table, schema)} "
                            f"WHERE {_in('id', retired)} AND NULLIF(log_file,'') IS NOT NULL")
            for row in rows:
                raw = row["log_file"]
                candidates[raw] = str(_allowed_log_path(raw))
        if not candidates:
            return
        # 候选只保存路径，不读取日志正文。两个源表各集合扫描一次，避免每条
        # 日志都全表查共享引用；临时表同时保留原路径和规范路径的精确匹配。
        self.run("CREATE TEMP TABLE retired_log_candidates (raw_file TEXT PRIMARY KEY,path TEXT NOT NULL) ON COMMIT DROP")
        self.run("INSERT INTO pg_temp.retired_log_candidates(raw_file,path) "
                 "SELECT raw_file,path FROM jsonb_to_recordset(%s::jsonb) c(raw_file TEXT,path TEXT)",
                 (_json([{"raw_file": raw, "path": path} for raw, path in candidates.items()]),))
        self.run("ANALYZE pg_temp.retired_log_candidates")
        self.run("CREATE TEMP TABLE retired_shared_log_paths (log_file TEXT PRIMARY KEY) ON COMMIT DROP")
        for table, schema, retired in sources:
            if self.has(table, "log_file", schema):
                self.run(f"INSERT INTO pg_temp.retired_shared_log_paths(log_file) "
                         f"SELECT DISTINCT log_file FROM {self.table(table, schema)} "
                         f"WHERE NOT ({_in('id', retired)}) AND log_file IN "
                         "(SELECT raw_file FROM pg_temp.retired_log_candidates UNION "
                         "SELECT path FROM pg_temp.retired_log_candidates) ON CONFLICT DO NOTHING")
        # 多个原路径可指向同一个规范文件；任一别名被保留业务引用就保留整份文件。
        self.run(f"INSERT INTO {postgres.qualified(_LOG_CLEANUP)}(path) "
                 "SELECT DISTINCT path FROM pg_temp.retired_log_candidates WHERE path NOT IN ("
                 "SELECT path FROM pg_temp.retired_log_candidates WHERE raw_file IN "
                 "(SELECT log_file FROM pg_temp.retired_shared_log_paths) OR path IN "
                 "(SELECT log_file FROM pg_temp.retired_shared_log_paths)) ON CONFLICT DO NOTHING")

    def prepare(self):
        # 排他表锁在取身份集合前持有到提交，旧进程不能在检测后重新插入/抢占。
        for schema, table in sorted(self.columns):
            if table.startswith(("operation_", "account_action_")) or table in {
                "account_operation_leases", "extract_link_provider_jobs", "extract_link_payment_orders",
                "runtime_config_values", "runtime_config_history", "registered_accounts", "app_collections",
                "runtime_workers", "proxy_leases", "browser_traffic_summaries",
            }:
                self.run(f"LOCK TABLE {_q(schema, table)} IN SHARE ROW EXCLUSIVE MODE")
        self.run(f"CREATE TABLE IF NOT EXISTS {postgres.qualified(_LOG_CLEANUP)} ("
                 "path TEXT PRIMARY KEY, attempts INTEGER NOT NULL DEFAULT 0, last_error_code TEXT, "
                 "created_at TIMESTAMPTZ NOT NULL DEFAULT now())")
        self.capture("retired_tasks", "operation_tasks", _retired("task_type"),
                     empty="id BIGINT,task_uuid TEXT,source_system TEXT,source_id TEXT,batch_id BIGINT")
        self.seed_command_coordinators()
        task_match = _in("id", "retired_tasks")
        self.refuse_active("operation_tasks", task_match)
        run_match = _in("task_id", "retired_tasks")
        self.capture("retired_runs", "operation_runs", run_match, empty="id BIGINT,run_uuid TEXT")
        self.refuse_active("operation_runs", _in("id", "retired_runs"))
        self.refuse_active_resources()
        batch_terms = [_retired("batch_type")] if self.has("operation_batches", "batch_type") else []
        batch_terms.append(_in("id", "retired_tasks", "batch_id"))
        # 共享批次存在保留任务时保留批次本身。
        no_kept_tasks = (f"NOT EXISTS (SELECT 1 FROM {self.table('operation_tasks')} t "
                         f"WHERE t.batch_id={self.table('operation_batches')}.id AND NOT ({_retired('t.task_type')}))"
                         if self.exists("operation_tasks") else "TRUE")
        self.capture("retired_batches", "operation_batches", f"({' OR '.join(batch_terms)}) AND {no_kept_tasks}")
        self.refuse_active("operation_batches", _in("id", "retired_batches"))
        self.capture("retired_legacy_tasks", "account_action_tasks", _retired("task_type"), schema=self.legacy_schema,
                     empty="id BIGINT,task_uuid TEXT,batch_id TEXT")
        legacy_match = _in("id", "retired_legacy_tasks")
        self.refuse_active("account_action_tasks", legacy_match, schema=self.legacy_schema)
        legacy_batch = self.match("account_action_batches", [("id", "retired_legacy_tasks", "batch_id")],
                                  schema=self.legacy_schema,
                                  extra=[_retired("action_type")] if self.has("account_action_batches", "action_type", self.legacy_schema) else [])
        if self.exists("account_action_tasks", self.legacy_schema):
            legacy_batch = f"({legacy_batch}) AND NOT EXISTS (SELECT 1 FROM {self.table('account_action_tasks', self.legacy_schema)} t " \
                           f"WHERE t.batch_id={self.table('account_action_batches', self.legacy_schema)}.id AND NOT ({_retired('t.task_type')}))"
        self.capture("retired_legacy_batches", "account_action_batches", legacy_batch,
                     schema=self.legacy_schema, empty="id TEXT")
        self.logs()


    def refuse_active_resources(self):
        table = "account_operation_leases"
        if self.has(table, "expires_at"):
            if self.run(f"SELECT 1 FROM {self.table(table)} WHERE {_in('run_id','retired_runs')} "
                        "AND expires_at>now() LIMIT 1"):
                raise RuntimeError("retired_features_active: 移除模块仍有有效账号租约，须先排空")
        table = "operation_resources"
        if self.has(table, "state"):
            confirmed = "state='released'"
            if all(self.has(table, column) for column in ("resource_type", "provider", "released_at")):
                from core.storage.operations.settlements import _CONFIRMED_RESOURCE_RELEASE_SQL
                confirmed = _CONFIRMED_RESOURCE_RELEASE_SQL
            if self.run(f"SELECT 1 FROM {self.table(table)} WHERE {_in('run_id','retired_runs')} "
                        f"AND NOT COALESCE({confirmed},FALSE) LIMIT 1"):
                raise RuntimeError("retired_features_active: 移除模块资源尚未确认释放，须先排空")


def apply_retirement(conn) -> None:
    """在调用方事务内清理，提交前绝不触碰日志文件。"""
    postgres._guard_production_schema()
    from core.storage.operations import common
    operation_schema = common._schema_name()
    legacy_schema = str(os.getenv("ACCOUNT_TASK_DB_SCHEMA") or postgres.schema_name()).strip()
    # 标识符校验由 quote_identifier 完成，不加载旧任务模块以免重新建表。
    postgres.quote_identifier(legacy_schema)
    if "unittest" in sys.modules or os.getenv("PYTEST_CURRENT_TEST") or os.getenv("TURB_TEST_DATABASE_LABEL"):
        targets = (postgres.schema_name(), operation_schema, legacy_schema)
        if any(not schema.startswith("test_") for schema in targets):
            raise RuntimeError("retired_features_unsafe_test_schema: 测试迁移的全部目标必须使用 test_ schema")
    cleanup = _Cleanup(conn, operation_schema, legacy_schema)
    cleanup.prepare()
    cleanup.permits()
    cleanup.bulk()
    cleanup.diagnostic_manifests()
    cleanup.trim_commands()
    cleanup.associated()
    cleanup.final()
    _schedule_bootstrap_cleanup(conn)
    from core.storage.retired_archives import schedule_archives
    schedule_archives(conn)
