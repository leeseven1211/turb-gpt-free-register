"""集合首写保留各 Run 的身份、修订和直接证据边界。"""

import json

class Cursor:
    def __init__(self):
        self.calls = []
        self.rowcount = 0

    def execute(self, query, params=None):
        self.calls.append((query, params))
        if query.lstrip().startswith("UPDATE"):
            self.rowcount = len(json.loads(params[0]))

    def fetchall(self):
        return [
            {"id": run_id, "task_id": 4 + run_id, "run_uuid": f"run-{run_id}", "execution_id": f"owner-{run_id}",
             "task_type": "registration_resume", "attempt_id": 3, "status": "stopped", "completed_at": None,
             "token": f"basis-{run_id}", "error_code": "user.interrupted", "error_message": "原始停止文案",
             "summary": {}, "progress_stage": "email"}
            for run_id in self.calls[-1][1][0]
        ]


def test_native_batch_diagnostic_validates_each_row_and_skips_event_references():
    from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur

    shared = {"primary": {"reason_code": "user.interrupted"}}
    cur = Cursor()
    count = write_terminal_run_diagnostics_cur(cur, observations={
        1: shared, 2: shared, 3: {**shared, "scope": {"run_id": "404"}},
        4: {"primary": {"reason_code": "user.interrupted", "evidence": {
            "source": "structured", "refs": [{"kind": "event", "event_id": "9"}],
        }}},
    }, source_systems=("synthetic",))

    assert count == 2
    assert len(cur.calls) == 2
    assert cur.calls[0][1][0] == [1, 2, 3]
    rejected = "diagnostic_revision=0"
    assert rejected in cur.calls[1][0]
    for row, run_id in zip(json.loads(cur.calls[1][1][0]), (1, 2), strict=True):
        assert row["id"] == run_id
        assert row["diagnostic"]["primary"]["reason_code"] == "user.interrupted"
        scope = row["diagnostic"]["scope"]
        assert (scope["run_id"], scope["execution_id"]) == (str(run_id), f"owner-{run_id}")
        assert row["diagnostic"]["basis"]["source_token"] == f"basis-{run_id}"


def test_native_batch_chunks_large_terminal_set_and_can_avoid_copying_parent_legacy_reason():
    from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur

    cur = Cursor()
    count = write_terminal_run_diagnostics_cur(
        cur, observations={run_id: {"primary": {"reason_code": "task_failure_diagnostics_missing"}}
                           for run_id in range(1, 502)},
        source_systems=("synthetic",), include_legacy=False,
    )

    assert count == 501
    assert [len(cur.calls[index][1][0]) for index in (0, 2)] == [500, 1]
    assert [len(json.loads(cur.calls[index][1][0])) for index in (1, 3)] == [500, 1]
    last, = json.loads(cur.calls[3][1][0])
    assert last["diagnostic"]["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert last["diagnostic"]["scope"]["run_id"] == "501"
