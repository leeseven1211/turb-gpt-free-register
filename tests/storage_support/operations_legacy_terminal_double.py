"""旧终态业务兼容测试的离线游标替身；不连接数据库。"""
from contextlib import nullcontext
import json
import pytest


class _TerminalRead:
    def __init__(self, events):
        self.events = events
        self.rows = []

    def execute(self, query, params):
        if "SELECT * FROM" in query:
            pytest.fail("终态收口查询了整段事件历史")
        assert "operation_events" in query
        stages = params[-1] if "effective_route" in query else params[1]
        latest = {}
        for event in reversed(self.events):
            if event["stage"] in stages:
                checkpoint = event["event_type"] in {"stage.success", "stage.failed"} if "DISTINCT ON (stage," in query else True
                latest.setdefault((event["stage"], checkpoint), event)
        self.rows = list(latest.values())

    def fetchone(self):
        return next(iter(self.rows), None)

    def fetchall(self):
        return self.rows


class _FinishCursor(_TerminalRead):
    def __init__(self):
        super().__init__([_event("login_password", "failed")])
        self.run = {"id": 2, "task_id": 3, "status": "running", "task_type": "token_refresh",
                    "progress_stage": "login_password", "parent_task_id": 4,
                    "data": {"remote_intent": {"kind": "remote_write", "action": "token_refresh", "receipt_state": "unknown"},
                             "remote_receipt": {"receipt_state": "unknown", "detail": {"response_observed": False}}}}
        self.actions = None

    def cursor(self):
        return nullcontext(self)

    def execute(self, query, params):
        if "FOR UPDATE OF r" in query:
            self.rows = [self.run]
        elif "operation_events" in query and "SELECT" in query:
            super().execute(query, params)
        elif "operation_runs" in query and "RETURNING" in query:
            status, _, _, _, category, code, message, summary, context, _ = params
            self.run.update(status=status, result_summary=json.loads(summary), error_category=category,
                            error_code=code, error_message=message,
                            data={**self.run["data"], **json.loads(context)})
            self.rows = [self.run]
        elif "operation_tasks" in query:
            self.actions = json.loads(params[5])
        elif "INSERT INTO" in query and "operation_events" in query:
            self.rows = [{"id": 5}]
        else:
            assert "operation_resources" in query


def _event(stage, state, event_id=1):
    return {"id": event_id, "run_id": 2, "stage": stage,
            "event_type": f"stage.{state}", "detail": {"step_state": state}}
