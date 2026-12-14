"""结算恢复策略测试的离线事务和查询结果。"""
from __future__ import annotations
import json
import re
from core.operations.settlement_contracts import SettlementDomain
from core.storage.operations import permits


class _RecoveryDatabase:
    """Stateful SQL boundary; the real recovery policy chooses every branch."""

    def __init__(self):
        domain_id = permits._domain_id(
            "postgresql://unit.invalid/no-connection", "test_recovery", "test_recovery",
        )
        self.domain = SettlementDomain("postgresql://unit.invalid/no-connection", "test_recovery",
                                       "test_recovery", domain_id)
        ticket = {"version": 1, "domain_id": domain_id,
                  "operation_schema": "test_recovery", "permit_schema": "test_recovery",
                  "permit_id": "permit-old", "execution_id": "execution-old",
                  "run_id": 7, "run_uuid": "run-old", "task_id": 3, "ticket_id": "ticket-old",
                  "owner": {"host_id": "host-old", "pid": 99, "process_start": "start-old"}}
        self.permit = {"permit_id": "permit-old", "execution_id": "execution-old",
                       "run_id": 7, "owner": ticket["owner"],
                       "metadata": {"settlement_ticket": ticket}, "released_at": None}
        self.run = {"id": 7, "task_id": 3, "run_uuid": "run-old",
                    "execution_id": "execution-old", "status": "running", "account_id": None,
                    "batch_id": None, "source_system": "native_operations",
                    "data": {}, "result_summary": {}, "task_type": "plan_check",
                    "heartbeat_stale": True}
        self.task = {"id": 3, "last_run_id": 7, "source_system": "native_operations",
                     "task_type": "plan_check", "parent_task_id": None, "status": "running"}
        self.receipt = None
        self.disposition = None
        self.resource_confirmation = None
        self.resources = []
        self.leases = []
        self.events = []
        self.queries = []
        self.depth = 0
        self.released_in_transaction = False
        self.fail_ack = False

    def __enter__(self):
        self.depth += 1
        return self

    def __exit__(self, exc_type, *_):
        self.depth -= 1
        if self.fail_ack and self.disposition and self.depth == 0 and exc_type is None:
            self.fail_ack = False
            raise ConnectionError("synthetic committed recovery ACK lost")
        return False

    def cursor(self, **_):
        return _RecoveryCursor(self)

    def release(self, *_args, **_kwargs):
        self.released_in_transaction = self.depth != 0
        if self.receipt or self.resource_confirmation or (
                self.disposition and self.disposition["result"]["resource_disposition"] == "no_blocking_resources"):
            self.permit["released_at"] = True
            return True
        return False


class _RecoveryCursor:
    def __init__(self, db):
        self.db, self.rows, self.rowcount = db, [], 0
        self.connection = db

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, query, params=()):
        sql = " ".join(str(query).split())
        named_parameters = params if isinstance(params, dict) else None
        if isinstance(params, dict):
            # 编译器的命名参数仍按原数据库假体的绑定顺序独立解释。
            ordered = []
            def parameter(match):
                ordered.append(params[match[1]])
                return "%s"
            sql = re.sub(r"%\(([^)]+)\)s(?:::[A-Z0-9_\[\]]+)?", parameter, sql)
            params = tuple(ordered)
            sql = re.sub(r'"[^"]+"\.(operation_\w+|account_operation_leases)\.', "", sql)
            sql = re.sub(r"\s*=\s*%s", "=%s", sql)
        self.db.queries.append((sql, params))
        self.rows, self.rowcount = [], 0
        if sql.startswith("SELECT") and "operation_execution_permits" in sql and "NOT EXISTS" not in sql:
            self.rows = [] if self.db.permit["released_at"] else [self.db.permit]
            if "AND permit_id > %s" in sql and self.db.permit["permit_id"] <= (
                    named_parameters["permit_id_1"] if named_parameters else params[0]):
                self.rows = []
        elif sql.startswith("SELECT") and "operation_settlement_receipts" in sql:
            self.rows = [self.db.receipt] if self.db.receipt else []
        elif sql.startswith("SELECT") and "operation_settlement_dispositions" in sql:
            self.rows = [self.db.disposition] if self.db.disposition else []
        elif sql.startswith("SELECT") and "operation_settlement_resource_confirmations" in sql:
            self.rows = [self.db.resource_confirmation] if self.db.resource_confirmation else []
        elif sql.startswith("SELECT") and "operation_batch_run_links" in sql:
            self.rows = [{"id": 55}]
        elif sql.startswith("SELECT") and "operation_resources" in sql:
            self.rows = self.db.resources[:]
            if "state <> 'released'" in sql or named_parameters and "released" in named_parameters.values() and "state !=" in sql:
                self.rows = [row for row in self.rows if row["state"] != "released"]
            elif "WHERE id=%s AND run_id=%s" in sql or named_parameters and "id_1" in named_parameters and "run_id_1" in named_parameters:
                self.rows = [row for row in self.rows if row["id"] == (named_parameters["id_1"] if named_parameters else params[0])]
        elif sql.startswith("SELECT") and "account_operation_leases" in sql:
            self.rows = self.db.leases[:]
        elif sql.startswith("SELECT") and "operation_tasks" in sql and "FOR UPDATE" in sql:
            self.rows = [self.db.task]
        elif sql.startswith("SELECT") and "operation_runs" in sql and "FOR UPDATE" in sql:
            self.rows = [self.db.run]
        elif sql.startswith("SELECT") and "AS token, t.task_type" in sql:
            self.rows = [{"token": "a" * 32, "task_type": self.db.task["task_type"],
                          "attempt_id": None, "summary": self.db.run["result_summary"],
                          "error_message": self.db.run.get("error_message")}]
        elif sql.startswith("SELECT account_id,task_id"):
            self.rows = [self.db.run]
        elif sql.startswith("SELECT") and "operation_runs" in sql:
            self.rows = [self.db.run]
        elif sql.startswith("INSERT INTO") and "operation_settlement_dispositions" in sql:
            result_value = named_parameters["result"] if named_parameters is not None else params[-2]
            result = json.loads(result_value) if isinstance(result_value, str) else result_value
            if named_parameters is not None:
                self.db.disposition = {"id": 1, **named_parameters, "result": result}
                self.rows = [self.db.disposition]
                return
            self.db.disposition = {
                "id": 1, "domain_id": params[0], "run_id": params[1], "run_uuid": params[2],
                "execution_id": params[3], "permit_id": params[4], "ticket_id": params[5],
                "disposition_kind": params[6], "result": result, "result_digest": params[-1],
            }
            self.rows = [self.db.disposition]
        elif sql.startswith("INSERT INTO") and "operation_settlement_resource_confirmations" in sql:
            if named_parameters is not None:
                self.db.resource_confirmation = dict(named_parameters)
                return
            self.db.resource_confirmation = {
                "disposition_id": params[0], "domain_id": params[1], "run_uuid": params[2],
                "execution_id": params[3], "permit_id": params[4], "ticket_id": params[5],
                "confirmation_uuid": params[6], "resources": json.loads(params[7]) if isinstance(params[7], str) else params[7],
                "resources_digest": params[8],
            }
        elif sql.startswith("INSERT INTO") and "operation_events" in sql:
            self.db.events.append(params)
            self.rows = [{"id": len(self.db.events)}]
        elif sql.startswith("UPDATE") and "operation_runs" in sql and (
                "SET diagnostic=" in sql or named_parameters and "diagnostic" in named_parameters):
            value = named_parameters["diagnostic"] if named_parameters else params[0]
            self.db.run.update(diagnostic=json.loads(value) if isinstance(value, str) else value, diagnostic_revision=1)
            self.rows = [self.db.run]
        elif sql.startswith("UPDATE") and "operation_runs" in sql and "WHERE id=%s" in sql:
            self.db.run["status"] = params[0]
            self.rowcount = 1
            self.rows = [self.db.run]
        elif sql.startswith("UPDATE") and "operation_tasks" in sql and "last_run_id=%s" in sql:
            if self.db.task["last_run_id"] == 7:
                self.db.task["status"] = params[0]
                self.rowcount = 1
        elif sql.startswith("UPDATE") and "operation_resources" in sql:
            for row in self.db.resources:
                if row["state"] == "acquired":
                    row["state"] = "reconciliation_required"

    def fetchall(self):
        return self.rows[:]

    def fetchone(self):
        return self.rows[0] if self.rows else None
