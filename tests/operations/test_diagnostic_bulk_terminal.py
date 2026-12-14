"""集合首写保留各 Run 的身份、修订和直接证据边界。"""
from tests.storage_support import internal_diagnostic_probes as probes

import json

from tests.storage_support.diagnostic_terminal_cursor import Cursor, diagnostic_update_rows, guards_first_diagnostic


def test_native_batch_diagnostic_validates_each_row_and_skips_event_references():
    from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur

    shared = {"primary": {"reason_code": "user.interrupted"}}
    cur = Cursor()
    count = probes.terminal_diagnostics(cur, observations={
        1: shared, 2: shared, 3: {**shared, "scope": {"run_id": "404"}},
        4: {"primary": {"reason_code": "user.interrupted", "evidence": {
            "source": "structured", "refs": [{"kind": "event", "event_id": "9"}],
        }}},
    }, source_systems=("synthetic",))

    assert count == 2
    assert len(cur.calls) == 2
    assert cur.calls[0][1][0] == [1, 2, 3]
    rejected = "diagnostic_revision=0"
    assert guards_first_diagnostic(cur.calls[1])
    for row, run_id in zip(diagnostic_update_rows(cur.calls[1]), (1, 2), strict=True):
        assert row["id"] == run_id
        assert row["diagnostic"]["primary"]["reason_code"] == "user.interrupted"
        scope = row["diagnostic"]["scope"]
        assert (scope["run_id"], scope["execution_id"]) == (str(run_id), f"owner-{run_id}")
        assert row["diagnostic"]["basis"]["source_token"] == f"basis-{run_id}"


def test_native_batch_chunks_large_terminal_set_and_can_avoid_copying_parent_legacy_reason():
    from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur

    cur = Cursor()
    count = probes.terminal_diagnostics(
        cur, observations={run_id: {"primary": {"reason_code": "task_failure_diagnostics_missing"}}
                           for run_id in range(1, 502)},
        source_systems=("synthetic",), include_legacy=False,
    )

    assert count == 501
    assert [len(cur.calls[index][1][0]) for index in (0, 2)] == [500, 1]
    assert [len(diagnostic_update_rows(cur.calls[index])) for index in (1, 3)] == [500, 1]
    last, = diagnostic_update_rows(cur.calls[3])
    assert last["diagnostic"]["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert last["diagnostic"]["scope"]["run_id"] == "501"
