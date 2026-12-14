"""退役迁移的批次、许可、关联清单和最终实体裁剪。"""
from __future__ import annotations


class _CleanupRelations:
    def bulk(self):
        batch = owner._in("batch_id", "retired_batches")
        self.capture("retired_rounds", "operation_batch_rounds", batch)
        selections = self.match("operation_selections", [("consumed_by_batch_id", "retired_batches", "id"),
            ("consumed_by_round_id", "retired_rounds", "id")],
            extra=[owner._retired("action_key")] if self.has("operation_selections", "action_key") else [])
        # 控制行和补轮成员选择均是明确归属，不把 basis_batch_id 当作所有权。
        if self.exists("operation_batch_controls"):
            selections += f" OR id IN (SELECT selection_id FROM {self.table('operation_batch_controls')} WHERE {batch})"
        if self.has("operation_batch_rounds", "member_selection_id"):
            selections += " OR id IN (SELECT member_selection_id FROM pg_temp.retired_rounds)"
        self.capture("retired_selections", "operation_selections", selections)
        self.capture("retired_targets", "operation_selection_targets", owner._in("selection_id", "retired_selections"))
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
                self.run(f"UPDATE {self.table(table)} SET {column}=NULL WHERE {owner._in(column, temporary)}")
        self.detach_preserved_target_references()
        # control_command_id 的反向延迟约束先解除再删命令。
        if self.has("operation_batch_rounds", "control_command_id"):
            self.run(f"UPDATE {self.table('operation_batch_rounds')} SET control_command_id=NULL WHERE {batch}")
        self.delete("operation_batch_control_commands", batch)
        self.delete("operation_batch_target_rounds", owner._in("id", "retired_target_rounds"))
        self.delete("operation_batch_rounds", owner._in("id", "retired_rounds"))
        self.delete("operation_batch_controls", batch)
        self.delete("operation_selection_targets", owner._in("id", "retired_targets"))
        self.delete("operation_selections", owner._in("id", "retired_selections"))

    def detach_preserved_target_references(self):
        table = "operation_selection_targets"
        changes = [(column, temporary) for column, temporary in (
            ("source_target_round_id", "retired_target_rounds"),
            ("canonical_target_id", "retired_targets"),
        ) if self.has(table, column)]
        if not changes:
            return
        relation = self.table(table)
        predicates = {column: f"{owner._in(column, temporary)} AND NOT ({owner._in('id', 'retired_targets')})"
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
            value["digest"] = owner._digest({key: item for key, item in value.items() if key != "digest"})
            assignments = "manifest=%s::jsonb"
            parameters = [owner._json(value)]
            if self.has(table, "manifest_hash"):
                assignments += ",manifest_hash=%s"
                parameters.append(owner._digest(value))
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
        self.delete("operation_settlement_receipts", owner._in("id", "retired_receipts"))
        self.delete("operation_settlement_dispositions", owner._in("id", "retired_dispositions"))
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
        self.delete("operation_bulk_mutation_commands", owner._in("id", "retired_commands"))
        self.delete("operation_projection_queue", self.match("operation_projection_queue", [("batch_id", "retired_batches", "id")]))

    def permits(self):
        schema = self.record_schema
        predicate = owner._retired("task_type")
        # run_id 只有在同一任务域才可作为额外关联依据；独立 schema 可能数字相撞。
        if self.has("operation_execution_permits", "run_id", schema):
            if self.operation_schema == self.record_schema:
                predicate += f" OR {owner._in('run_id', 'retired_runs')}"
            elif self.has("operation_execution_permits", "metadata", schema):
                predicate += f" OR ({owner._in('run_id', 'retired_runs')} AND " \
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
                              schema=schema, extra=[owner._retired("task_type")] if self.has("operation_execution_requests", "task_type", schema) else [])
        self.delete("operation_execution_requests", requests, schema)
        self.delete("operation_execution_permits", owner._in("permit_id", "retired_permits", "permit_id"), schema)
        cursor = "operation_execution_dispatch_cursor"
        if self.has(cursor, "task_type", schema):
            self.run(f"UPDATE {self.table(cursor, schema)} SET task_type='' WHERE {owner._retired('task_type')}")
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
                self.run(f"CREATE INDEX IF NOT EXISTS {owner.postgres.quote_identifier(name)} "
                         f"ON {self.table(table)} ({owner.postgres.quote_identifier(column)})")

    def final(self):
        self.ensure_task_reference_indexes()
        # 独占表用 RESTRICT 删除，意外外部依赖会使整笔迁移回滚。
        for table in ("extract_link_payment_orders", "extract_link_provider_jobs"):
            self.run(f"DROP TABLE IF EXISTS {self.table(table)}")
        for column in ("parent_task_id", "root_task_id"):
            if self.has("operation_tasks", column):
                self.run(f"UPDATE {self.table('operation_tasks')} SET {column}=NULL WHERE {owner._in(column, 'retired_tasks')}")
        self.delete("operation_runs", owner._in("id", "retired_runs"))
        self.delete("operation_tasks", owner._in("id", "retired_tasks"))
        self.delete("operation_batches", owner._in("id", "retired_batches"))
        self.delete("account_action_events", self.match("account_action_events", [("task_id", "retired_legacy_tasks", "id")],
                    schema=self.legacy_schema), self.legacy_schema)
        self.delete("account_action_tasks", owner._in("id", "retired_legacy_tasks"), self.legacy_schema)
        self.delete("account_action_batches", owner._in("id", "retired_legacy_batches"), self.legacy_schema)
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
                    self.run(f"ALTER TABLE {owner._q(schema, table)} DROP COLUMN {owner.postgres.quote_identifier(column)}")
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


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.retired_features as owner
