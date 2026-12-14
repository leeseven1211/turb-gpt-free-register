"""退役迁移的协调命令依赖裁剪与回执修整。"""
from __future__ import annotations


class _CleanupCommands:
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
                    f"WHERE {owner._in('task_id', 'retired_tasks')}")}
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
                                 f"AND NOT ({owner._in('t.id', 'retired_tasks')}) "
                                 "AND t.task_type IN ('bulk_mutation','task_terminate_bulk')", (task_id,))
                if found:
                    self.run(f"INSERT INTO pg_temp.retired_tasks SELECT * FROM {self.table('operation_tasks')} WHERE id=%s", (task_id,))
                    added = True
            if not added:
                break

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
                    args.append(owner._json(value) if value is not None else None)
            if self.has("operation_bulk_mutation_commands", "payload_hash"):
                parameters = row.get("parameters") or {}
                if row["operation"] == "task_center_team_retry":
                    # Team 入口使用 action/task_ids，目标按数字排序。
                    payload = {"action": parameters.get("action"), "task_ids": sorted(set(kept))}
                elif row["operation"] == "operation_terminate":
                    payload = {"operation": row["operation"], "targets": sorted(kept), "parameters": {}}
                else:
                    # 通用 worker 按 JSON 文本对去重目标排序，保持其原始契约。
                    canonical = sorted({owner._digest(value):value for value in inputs}.values(), key=owner._json)
                    payload = {"operation": row["operation"], "targets": canonical, "parameters": parameters}
                assignments.append("payload_hash=%s")
                args.append(owner._digest(payload))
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
                        self.run(f"UPDATE {self.table('operation_bulk_mutation_receipts')} SET items=%s::jsonb WHERE ctid=%s::tid", (owner._json(items),receipt["locator"]))
                    else:
                        self.delete("operation_bulk_mutation_receipts", "ctid='%s'::tid" % receipt["locator"])


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.retired_features as owner
