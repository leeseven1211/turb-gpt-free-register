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


def _allowed_log_path(raw: str) -> Path:
    path = Path(raw)
    if not path.is_absolute():
        raise ValueError("retired_features_log_outside_roots: 日志必须使用绝对路径")
    # 同时核验原路径和解析后的路径，拒绝 .. 或符号链接逃逸。
    resolved = path.resolve()
    roots = (task_log_root().resolve(), *legacy_log_roots())
    if not any(resolved != root and resolved.is_relative_to(root) for root in roots):
        raise ValueError("retired_features_log_outside_roots: 日志不在已配置根目录")
    if resolved.is_dir():
        raise ValueError("retired_features_log_not_file: 拒绝删除目录")
    return resolved


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()


class _Cleanup:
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

    def command_rows(self):
        table = "operation_bulk_mutation_commands"
        if not self.has(table, "targets") or not self.has(table, "operation"):
            return []
        return self.run(f"SELECT * FROM {self.table(table)} WHERE operation IN "
                        "('operation_terminate','task_center_team_retry','task_diagnostic_correct')")

    def target_ids(self, operation):
        if operation == "task_diagnostic_correct":
            if not self.exists("operation_runs"):
                return set()
            return {str(row["id"]) for row in self.run(f"SELECT id FROM {self.table('operation_runs')} "
                    f"WHERE {_in('task_id', 'retired_tasks')}")}
        return {str(row["id"]) for row in self.run("SELECT id FROM pg_temp.retired_tasks")}

    def seed_command_coordinators(self):
        # 只纳入目标全部归属退役业务的协调任务，账号类命令的数字目标不参与。
        while True:
            added = False
            for row in self.command_rows():
                targets = row.get("targets")
                task_id = row.get("task_id")
                if not task_id or not isinstance(targets, list) or not targets:
                    continue
                retired_ids = self.target_ids(row["operation"])
                if not all(str(value) in retired_ids for value in targets):
                    continue
                found = self.run(f"SELECT t.id FROM {self.table('operation_tasks')} t WHERE t.id=%s "
                                 f"AND NOT ({_in('t.id', 'retired_tasks')}) "
                                 "AND t.task_type IN ('bulk_mutation','task_terminate_bulk')", (task_id,))
                if found:
                    self.run(f"INSERT INTO pg_temp.retired_tasks SELECT * FROM {self.table('operation_tasks')} WHERE id=%s", (task_id,))
                    added = True
            if not added:
                break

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

    def trim_commands(self):
        task_ids = {str(row["id"]) for row in self.run("SELECT id FROM pg_temp.retired_tasks")}
        run_ids = {str(row["id"]) for row in self.run("SELECT id FROM pg_temp.retired_runs")}
        def scrub(value):
            if isinstance(value, dict):
                return {key: scrub(item) for key, item in value.items()
                        if not (key in {"task_id", "parent_task_id", "root_task_id"} and str(item) in task_ids)
                        and not (key in {"run_id", "parent_run_id", "source_run_id"} and str(item) in run_ids)}
            if isinstance(value, list):
                return [scrub(item) for item in value]
            return value
        for row in self.command_rows():
            targets = row.get("targets")
            if not isinstance(targets, list):
                continue
            retired_ids = run_ids if row["operation"] == "task_diagnostic_correct" else task_ids
            removed = {str(value) for value in targets if str(value) in retired_ids}
            if not removed:
                continue
            task_id = row.get("task_id")
            if task_id:
                self.refuse_active("operation_tasks", "id=%s" % int(task_id))
                self.refuse_active("operation_runs", "task_id=%s" % int(task_id))
            command_id = int(row["id"])
            kept = [value for value in targets if str(value) not in removed]
            if not kept:
                for table in ("operation_bulk_mutation_receipts", "operation_bulk_terminate_targets"):
                    self.delete(table, "command_id=%s" % command_id)
                if self.has("operation_diagnostic_manifests", "command_id"):
                    self.run(f"UPDATE {self.table('operation_diagnostic_manifests')} SET command_id=NULL WHERE command_id=%s", (command_id,))
                self.delete("operation_bulk_mutation_commands", "id=%s" % command_id)
                continue
            inputs = [value for value in row.get("input_targets", targets) if str(value) not in removed]
            result = row.get("result")
            if isinstance(result, dict):
                result = dict(result)
                for key in ("items", "accepted", "skipped"):
                    if isinstance(result.get(key), list):
                        result[key] = [scrub(item) for item in result[key]
                            if str(item.get("key", item.get("task_id", item.get("run_id")))) not in removed]
                items = result.get("items")
                if isinstance(items, list):
                    result.update(requested_count=len(inputs), unique_count=len(kept), duplicate_count=len(inputs)-len(kept),
                        updated_count=sum(item.get("status")=="updated" for item in items),
                        skipped_count=sum(item.get("status")=="skipped" for item in items),
                        failed_count=sum(item.get("status")=="failed" for item in items))
                for key in ("accepted", "skipped"):
                    if isinstance(result.get(key), list):
                        result[f"{key}_count"] = len(result[key])
                result = scrub(result)
            updates = {"targets": kept, "input_targets": inputs, "result": result}
            assignments, args = [], []
            for column, value in updates.items():
                if self.has("operation_bulk_mutation_commands", column):
                    assignments.append(f"{column}=%s::jsonb")
                    args.append(_json(value) if value is not None else None)
            if self.has("operation_bulk_mutation_commands", "payload_hash"):
                parameters = row.get("parameters") or {}
                if row["operation"] == "task_center_team_retry":
                    # Team 入口使用 action/task_ids，目标按数字排序。
                    payload = {"action": parameters.get("action"), "task_ids": sorted(set(kept))}
                elif row["operation"] == "operation_terminate":
                    payload = {"operation": row["operation"], "targets": sorted(kept), "parameters": {}}
                else:
                    # 通用 worker 按 JSON 文本对去重目标排序，保持其原始契约。
                    canonical = sorted({_digest(value):value for value in inputs}.values(), key=_json)
                    payload = {"operation": row["operation"], "targets": canonical, "parameters": parameters}
                assignments.append("payload_hash=%s")
                args.append(_digest(payload))
            if self.has("operation_bulk_mutation_commands", "duplicate_count"):
                assignments.append("duplicate_count=%s")
                args.append(len(inputs)-len(kept))
            self.run(f"UPDATE {self.table('operation_bulk_mutation_commands')} SET {','.join(assignments)} WHERE id=%s", (*args,command_id))
            if self.has("operation_bulk_mutation_receipts", "items"):
                # chunk_index 可有空洞，回执页按原序展示，不移动其它块的幂等身份。
                rows = self.run(f"SELECT ctid::text AS locator,items FROM {self.table('operation_bulk_mutation_receipts')} WHERE command_id=%s", (command_id,))
                for receipt in rows:
                    items = [scrub(item) for item in receipt["items"] if str(item.get("key")) not in removed]
                    if items:
                        self.run(f"UPDATE {self.table('operation_bulk_mutation_receipts')} SET items=%s::jsonb WHERE ctid=%s::tid", (_json(items),receipt["locator"]))
                    else:
                        self.delete("operation_bulk_mutation_receipts", "ctid='%s'::tid" % receipt["locator"])

    def bulk(self):
        batch = _in("batch_id", "retired_batches")
        self.capture("retired_rounds", "operation_batch_rounds", batch)
        selections = self.match("operation_selections", [("consumed_by_batch_id", "retired_batches", "id"),
            ("consumed_by_round_id", "retired_rounds", "id")],
            extra=[_retired("action_key")] if self.has("operation_selections", "action_key") else [])
        # 控制行和补轮成员选择均是明确归属，不把 basis_batch_id 当作所有权。
        if self.exists("operation_batch_controls"):
            selections += f" OR id IN (SELECT selection_id FROM {self.table('operation_batch_controls')} WHERE {batch})"
        if self.has("operation_batch_rounds", "member_selection_id"):
            selections += " OR id IN (SELECT member_selection_id FROM pg_temp.retired_rounds)"
        self.capture("retired_selections", "operation_selections", selections)
        self.capture("retired_targets", "operation_selection_targets", _in("selection_id", "retired_selections"))
        self.capture("retired_target_rounds", "operation_batch_target_rounds", self.match("operation_batch_target_rounds", [
            ("batch_id", "retired_batches", "id"), ("round_id", "retired_rounds", "id"),
            ("member_target_id", "retired_targets", "id")]))
        self.delete("operation_projection_outbox", self.match("operation_projection_outbox", [
            ("target_round_id", "retired_target_rounds", "id"), ("task_id", "retired_tasks", "id"),
            ("task_id_snapshot", "retired_tasks", "id")]))
        self.delete("operation_batch_run_links", self.match("operation_batch_run_links", [
            ("target_round_id", "retired_target_rounds", "id"), ("task_id", "retired_tasks", "id"),
            ("run_id", "retired_runs", "id"), ("task_id_snapshot", "retired_tasks", "id"),
            ("run_id_snapshot", "retired_runs", "id")]))
        # 延迟外键交叉引用先置空，保留业务的历史引用也只解除退役目标关联。
        for table, column, temporary in (
            ("operation_batch_controls", "initial_round_id", "retired_rounds"),
            ("operation_selections", "consumed_by_round_id", "retired_rounds"),
            ("operation_selections", "basis_batch_id", "retired_batches"),
            ("operation_selection_targets", "latest_requested_round_id", "retired_rounds"),
            ("operation_batch_target_rounds", "retry_from_target_round_id", "retired_target_rounds"),
        ):
            if self.has(table, column):
                self.run(f"UPDATE {self.table(table)} SET {column}=NULL WHERE {_in(column, temporary)}")
        self.detach_preserved_target_references()
        # control_command_id 的反向延迟约束先解除再删命令。
        if self.has("operation_batch_rounds", "control_command_id"):
            self.run(f"UPDATE {self.table('operation_batch_rounds')} SET control_command_id=NULL WHERE {batch}")
        self.delete("operation_batch_control_commands", batch)
        self.delete("operation_batch_target_rounds", _in("id", "retired_target_rounds"))
        self.delete("operation_batch_rounds", _in("id", "retired_rounds"))
        self.delete("operation_batch_controls", batch)
        self.delete("operation_selection_targets", _in("id", "retired_targets"))
        self.delete("operation_selections", _in("id", "retired_selections"))

    def detach_preserved_target_references(self):
        table = "operation_selection_targets"
        changes = [(column, temporary) for column, temporary in (
            ("source_target_round_id", "retired_target_rounds"),
            ("canonical_target_id", "retired_targets"),
        ) if self.has(table, column)]
        if not changes:
            return
        relation = self.table(table)
        predicates = {column: f"{_in(column, temporary)} AND NOT ({_in('id', 'retired_targets')})"
                      for column, temporary in changes}
        if not self.run(f"SELECT 1 FROM {relation} WHERE " + " OR ".join(
                f"({predicate})" for predicate in predicates.values()) + " LIMIT 1"):
            return
        # 原冻结守卫没有维护例外。外层已锁定该表；只在此保存点内临时暂停
        # 唯一对应触发器，精准解除保留行的退役引用，并恢复原O/D/R/A状态。
        # 任何失败回滚此保存点，触发器状态和行变更一并恢复。
        with self.conn.transaction():
            trigger = self.run("SELECT tgenabled FROM pg_trigger WHERE tgrelid=%s::regclass "
                               "AND tgname='bulk_frozen_target' AND NOT tgisinternal", (relation,))
            original = trigger[0]["tgenabled"] if trigger else None
            if original is not None and original != "D":
                self.run(f"ALTER TABLE {relation} DISABLE TRIGGER bulk_frozen_target")
            for column, predicate in predicates.items():
                self.run(f"UPDATE {relation} SET {column}=NULL WHERE {predicate}")
            if original is not None and original != "D":
                restore = {"O": "ENABLE", "R": "ENABLE REPLICA", "A": "ENABLE ALWAYS"}[original]
                self.run(f"ALTER TABLE {relation} {restore} TRIGGER bulk_frozen_target")

    def diagnostic_manifests(self):
        table = "operation_diagnostic_manifests"
        if not self.has(table, "manifest"):
            return
        run_ids = {str(row["id"]) for row in self.run("SELECT id FROM pg_temp.retired_runs")}
        run_uuids = {row["run_uuid"] for row in self.run("SELECT run_uuid FROM pg_temp.retired_runs")}
        task_uuids = {row["task_uuid"] for row in self.run("SELECT task_uuid FROM pg_temp.retired_tasks")}
        for row in self.run(f"SELECT id,manifest FROM {self.table(table)} WHERE jsonb_typeof(manifest->'entries')='array'"):
            value = row["manifest"]
            entries = value["entries"]
            def retired(entry):
                proposal = entry.get("proposal", {}) if isinstance(entry, dict) else {}
                return (str(proposal.get("run_id")) in run_ids or proposal.get("run_uuid") in run_uuids
                        or proposal.get("task_uuid") in task_uuids)
            kept = [entry for entry in entries if not retired(entry)]
            if len(kept) == len(entries):
                continue
            if not kept:
                self.delete(table, "id=%s" % int(row["id"]))
                continue
            value = {**value, "entries": kept}
            value["digest"] = _digest({key: item for key, item in value.items() if key != "digest"})
            assignments = "manifest=%s::jsonb"
            parameters = [_json(value)]
            if self.has(table, "manifest_hash"):
                assignments += ",manifest_hash=%s"
                parameters.append(_digest(value))
            self.run(f"UPDATE {self.table(table)} SET {assignments} WHERE id=%s", (*parameters, row["id"]))

    def associated(self):
        identity = [("task_id", "retired_tasks", "id"), ("run_id", "retired_runs", "id"),
                    ("run_uuid", "retired_runs", "run_uuid"), ("task_uuid", "retired_tasks", "task_uuid")]
        self.capture("retired_receipts", "operation_settlement_receipts", self.match("operation_settlement_receipts", identity))
        self.capture("retired_dispositions", "operation_settlement_dispositions", self.match("operation_settlement_dispositions", identity))
        for table in ("operation_settlement_cleanup", "operation_settlement_handoffs"):
            self.delete(table, self.match(table, [*identity, ("receipt_id", "retired_receipts", "id")]))
        self.delete("operation_settlement_resource_confirmations", self.match("operation_settlement_resource_confirmations",
                    [*identity, ("disposition_id", "retired_dispositions", "id")]))
        self.delete("operation_settlement_receipts", _in("id", "retired_receipts"))
        self.delete("operation_settlement_dispositions", _in("id", "retired_dispositions"))
        for table in ("operation_diagnostic_revisions", "operation_diagnostic_manifests", "operation_events",
                      "operation_batch_items", "operation_bulk_mutation_receipts", "operation_bulk_terminate_targets",
                      "account_operation_leases", "operation_resources"):
            self.delete(table, self.match(table, identity))
        for table in ("proxy_leases", "browser_traffic_summaries"):
            self.delete(table, self.match(table, [("operation_task_id", "retired_tasks", "id"),
                        ("operation_run_id", "retired_runs", "id")], schema=self.record_schema), self.record_schema)
        # dependencies 没有 FK，source 身份不能与其它系统仅按数字 id 混用。
        if self.exists("operation_task_dependencies"):
            terms = [f"({prefix}_source_system,{prefix}_source_id) IN "
                     "(SELECT source_system,source_id FROM pg_temp.retired_tasks)" for prefix in ("parent", "child")]
            for prefix in ("parent", "child"):
                terms.append(f"({prefix}_source_system='webui_runtime' AND "
                             f"{prefix}_source_id IN (SELECT id::text FROM pg_temp.retired_tasks))")
                terms.append(f"({prefix}_source_system='account_action_tasks' AND "
                             f"{prefix}_source_id IN (SELECT id::text FROM pg_temp.retired_legacy_tasks))")
            self.delete("operation_task_dependencies", " OR ".join(terms))
        commands = self.match("operation_bulk_mutation_commands", identity)
        self.capture("retired_commands", "operation_bulk_mutation_commands", commands)
        for table in ("operation_bulk_mutation_receipts", "operation_bulk_terminate_targets"):
            self.delete(table, self.match(table, [("command_id", "retired_commands", "id")]))
        self.delete("operation_bulk_mutation_commands", _in("id", "retired_commands"))
        self.delete("operation_projection_queue", self.match("operation_projection_queue", [("batch_id", "retired_batches", "id")]))

    def permits(self):
        schema = self.record_schema
        predicate = _retired("task_type")
        # run_id 只有在同一任务域才可作为额外关联依据；独立 schema 可能数字相撞。
        if self.has("operation_execution_permits", "run_id", schema):
            if self.operation_schema == self.record_schema:
                predicate += f" OR {_in('run_id', 'retired_runs')}"
            elif self.has("operation_execution_permits", "metadata", schema):
                predicate += f" OR ({_in('run_id', 'retired_runs')} AND " \
                             "metadata->'settlement_ticket'->>'operation_schema'=%s)"
        self.capture("retired_permits", "operation_execution_permits", "FALSE", schema=schema,
                     empty="permit_id TEXT,execution_key TEXT")
        if self.exists("operation_execution_permits", schema):
            params = (self.operation_schema,) if "%s" in predicate else ()
            self.run(f"INSERT INTO pg_temp.retired_permits SELECT * FROM {self.table('operation_execution_permits', schema)} "
                     f"WHERE {predicate}", params)
            if self.has("operation_execution_permits", "released_at", schema):
                active = self.run("SELECT 1 FROM pg_temp.retired_permits WHERE released_at IS NULL LIMIT 1")
                if active:
                    raise RuntimeError("retired_features_active: 移除模块仍有未释放执行许可，须先排空")
        self.delete("operation_execution_permit_scopes", self.match("operation_execution_permit_scopes", [
            ("permit_id", "retired_permits", "permit_id")], schema=schema), schema)
        requests = self.match("operation_execution_requests", [("execution_key", "retired_permits", "execution_key")],
                              schema=schema, extra=[_retired("task_type")] if self.has("operation_execution_requests", "task_type", schema) else [])
        self.delete("operation_execution_requests", requests, schema)
        self.delete("operation_execution_permits", _in("permit_id", "retired_permits", "permit_id"), schema)
        cursor = "operation_execution_dispatch_cursor"
        if self.has(cursor, "task_type", schema):
            self.run(f"UPDATE {self.table(cursor, schema)} SET task_type='' WHERE {_retired('task_type')}")
        for column in ("batches",):
            if self.has(cursor, column, schema):
                self.run(f"UPDATE {self.table(cursor, schema)} c SET {column}=COALESCE((SELECT jsonb_object_agg(key,value) "
                         f"FROM jsonb_each(c.{column}) WHERE split_part(key,':',1) NOT IN "
                         "('extract_link','account_inspection','account_inspection_batch','account_inspection_item')), '{}'::jsonb)")

    def ensure_task_reference_indexes(self):
        # PostgreSQL 不会自动给引用端外键建索引；逐条删除 Task 时，FK 检查和
        # owned-delete 守卫都需要这些前导列，避免反复扫描仍保留的业务行。
        for name, table, column in (
            ("idx_operation_tasks_parent", "operation_tasks", "parent_task_id"),
            ("idx_operation_tasks_root", "operation_tasks", "root_task_id"),
            ("idx_run_link_task", "operation_batch_run_links", "task_id"),
            ("idx_projection_task", "operation_projection_outbox", "task_id"),
            ("idx_bulk_mutation_commands_task", "operation_bulk_mutation_commands", "task_id"),
        ):
            if self.has(table, column):
                self.run(f"CREATE INDEX IF NOT EXISTS {postgres.quote_identifier(name)} "
                         f"ON {self.table(table)} ({postgres.quote_identifier(column)})")

    def final(self):
        self.ensure_task_reference_indexes()
        # 独占表用 RESTRICT 删除，意外外部依赖会使整笔迁移回滚。
        for table in ("extract_link_payment_orders", "extract_link_provider_jobs"):
            self.run(f"DROP TABLE IF EXISTS {self.table(table)}")
        for column in ("parent_task_id", "root_task_id"):
            if self.has("operation_tasks", column):
                self.run(f"UPDATE {self.table('operation_tasks')} SET {column}=NULL WHERE {_in(column, 'retired_tasks')}")
        self.delete("operation_runs", _in("id", "retired_runs"))
        self.delete("operation_tasks", _in("id", "retired_tasks"))
        self.delete("operation_batches", _in("id", "retired_batches"))
        self.delete("account_action_events", self.match("account_action_events", [("task_id", "retired_legacy_tasks", "id")],
                    schema=self.legacy_schema), self.legacy_schema)
        self.delete("account_action_tasks", _in("id", "retired_legacy_tasks"), self.legacy_schema)
        self.delete("account_action_batches", _in("id", "retired_legacy_batches"), self.legacy_schema)
        if self.has("operation_bulk_terminate_targets", "children"):
            self.run(f"ALTER TABLE {self.table('operation_bulk_terminate_targets')} DROP COLUMN children")
        for table, column in (("operation_execution_requests", "dispatch_lane"),
                              ("operation_execution_dispatch_cursor", "lanes")):
            if self.has(table, column, self.record_schema):
                self.run(f"ALTER TABLE {self.table(table, self.record_schema)} DROP COLUMN {column}")
        for (schema, table), columns in self.columns.items():
            prefixes = (("extract_link_",) if table == "registered_accounts" and schema == self.record_schema
                        else ("task_extract_", "run_extract_") if table in {"operation_tasks", "operation_runs"}
                        and schema == self.operation_schema else ())
            for column in sorted(columns):
                if prefixes and column.startswith(prefixes):
                    self.run(f"ALTER TABLE {_q(schema, table)} DROP COLUMN {postgres.quote_identifier(column)}")
        if self.has("registered_accounts", "data", self.record_schema):
            self.run(f"UPDATE {self.table('registered_accounts', self.record_schema)} a SET data="
                     "a.data - ARRAY(SELECT key FROM jsonb_object_keys(a.data) key WHERE starts_with(key,'extract_link_')) "
                     "WHERE jsonb_typeof(data)='object' AND EXISTS "
                     "(SELECT 1 FROM jsonb_object_keys(a.data) key WHERE starts_with(key,'extract_link_'))")
        if self.has("runtime_workers", "status", self.record_schema):
            self.run(f"UPDATE {self.table('runtime_workers', self.record_schema)} SET "
                     "status=status #- '{components,extract_executor}' WHERE jsonb_typeof(status)='object'")
        if self.has("app_collections", "payload", self.record_schema):
            # 旧行级迁移工具确认的账号集合名；注册任务及其它集合完全保留。
            self.run(f"""UPDATE {self.table('app_collections', self.record_schema)} c SET payload=COALESCE((
                SELECT jsonb_agg(CASE WHEN jsonb_typeof(item)='object' THEN
                    (item - ARRAY(SELECT key FROM jsonb_object_keys(item) key WHERE starts_with(key,'extract_link_')))
                    || CASE WHEN jsonb_typeof(item->'data')='object' THEN jsonb_build_object('data',
                        (item->'data') - ARRAY(SELECT key FROM jsonb_object_keys(item->'data') key WHERE starts_with(key,'extract_link_')))
                        ELSE '{{}}'::jsonb END
                    ELSE item END ORDER BY position)
                FROM jsonb_array_elements(c.payload) WITH ORDINALITY e(item,position)), '[]'::jsonb)
                WHERE name='注册成功的邮箱.json' AND jsonb_typeof(payload)='array'""")
        for table in ("runtime_config_values", "runtime_config_history"):
            if self.exists(table, self.record_schema):
                self.run(f"DELETE FROM {self.table(table, self.record_schema)} WHERE "
                         "starts_with(key,'EXTRACT_LINK_') OR starts_with(key,'ACCOUNT_INSPECTION_') "
                         "OR starts_with(key,'BROWSER_USE_') OR starts_with(key,'SKYVERN_') OR starts_with(key,'CLOAK_')")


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


def drain_pending_logs() -> None:
    """只消费已提交清单；逐文件删除并独立提交进度，可在进程重启后继续。"""
    postgres._guard_production_schema()
    table = postgres.qualified(_LOG_CLEANUP)
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS name", (table,))
        if not cur.fetchone()["name"]:
            return
        cur.execute(f"SELECT path FROM {table} ORDER BY path")
        paths = [row["path"] for row in cur.fetchall()]
    for raw in paths:
        try:
            path = _allowed_log_path(raw)
            path.unlink(missing_ok=True)
        except (OSError, ValueError) as exc:
            with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {table} SET attempts=attempts+1,last_error_code=%s WHERE path=%s",
                            (type(exc).__name__, raw))
            raise RuntimeError("retired_features_log_unlink_failed: 清理失败，待删清单已保留，可重试") from exc
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {table} WHERE path=%s", (raw,))


def _schedule_bootstrap_cleanup(conn):
    from config.env_loader import dotenv_loading_disabled, env_path
    # 隔离测试不得读取工作区 .env；显式临时 bootstrap 仍可验证该文件迁移。
    if dotenv_loading_disabled() and not os.getenv("TURB_BOOTSTRAP_ENV_FILE"):
        return
    path = env_path()
    if not path.exists():
        return
    with conn.cursor() as cur:
        cur.execute(f"CREATE TABLE IF NOT EXISTS {postgres.qualified(_BOOTSTRAP_CLEANUP)} ("
                    "path TEXT PRIMARY KEY,attempts INTEGER NOT NULL DEFAULT 0,last_error_code TEXT)")
        cur.execute(f"INSERT INTO {postgres.qualified(_BOOTSTRAP_CLEANUP)} (path) VALUES (%s) ON CONFLICT DO NOTHING",
                    (str(path.resolve()),))


def _clean_bootstrap(path):
    from config.env_loader import env_file_lock, env_path
    from dotenv.parser import parse_stream
    with env_file_lock():
        if env_path().resolve() != path:
            raise ValueError("retired_features_bootstrap_path_changed")
        original = path.read_bytes()
        text = original.decode("utf-8")
        retained = []
        for binding in parse_stream(io.StringIO(text)):
            raw = binding.original.string
            if binding.error:
                # 无法完整解析的退役赋值不可只删除首行，避免留下多行值或破坏其它配置。
                if re.search(r"(?m)^[ \t]*(?:export[ \t]+)?(?:EXTRACT_LINK_|ACCOUNT_INSPECTION_|BROWSER_USE_|SKYVERN_|CLOAK_)", raw):
                    raise ValueError("retired_features_bootstrap_parse_failed")
            if binding.key and binding.key.startswith(CONFIG_PREFIXES):
                match = re.search(r"(?m)^[ \t]*(?:export[ \t]+)?" + re.escape(binding.key) + r"[ \t]*=", raw)
                if match is None:
                    raise ValueError("retired_features_bootstrap_parse_failed")
                retained.append(raw[:match.start()])
            else:
                retained.append(raw)
        updated = "".join(retained).encode("utf-8")
        if updated != original:
            mode = stat.S_IMODE(path.stat().st_mode)
            descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.retired-", dir=path.parent)
            temporary_path = Path(temporary)
            try:
                with os.fdopen(descriptor, "wb") as stream:
                    os.fchmod(stream.fileno(), mode)
                    stream.write(updated)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary_path, path)
            finally:
                temporary_path.unlink(missing_ok=True)
        for key in tuple(os.environ):
            if key.startswith(CONFIG_PREFIXES):
                os.environ.pop(key, None)


def drain_pending_files() -> None:
    """完成已提交的文件清理；任一失败均保留持久标记并向启动方报错。"""
    drain_pending_logs()
    table = postgres.qualified(_BOOTSTRAP_CLEANUP)
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS name", (table,))
        if cur.fetchone()["name"]:
            cur.execute(f"SELECT path FROM {table} ORDER BY path")
            paths = [Path(row["path"]) for row in cur.fetchall()]
        else:
            paths = []
    for path in paths:
        try:
            _clean_bootstrap(path)
        except (OSError, ValueError) as exc:
            with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {table} SET attempts=attempts+1,last_error_code=%s WHERE path=%s",
                            (type(exc).__name__, str(path)))
            raise RuntimeError("retired_features_bootstrap_cleanup_failed: 启动配置清理失败，可重试") from exc
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {table} WHERE path=%s", (str(path),))

    from core.storage.retired_archives import drain_archives
    drain_archives()
