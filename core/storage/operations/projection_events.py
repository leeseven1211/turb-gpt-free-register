"""历史账号事件与注册事实事件的兼容投影。"""
from __future__ import annotations

from core.operations.stages import normalize_stage, normalize_step_state
from core.storage.operations import common as _common


def _upsert_account_event(cur, event: dict, task_map: dict[int, int]) -> None:
    legacy_task_id = int(event["task_id"])
    operation_task_id = task_map.get(legacy_task_id)
    if not operation_task_id:
        return
    cur.execute(
        f"SELECT id FROM {_common._table('operation_runs')} WHERE source_system='account_action_tasks' AND source_id=%s",
        (str(legacy_task_id),),
    )
    run = cur.fetchone()
    level = str(event.get("level") or "INFO").upper()
    raw_stage = str(event.get("stage") or "event")
    stage = normalize_stage(raw_stage)
    detail = dict(event.get("detail")) if isinstance(event.get("detail"), dict) else {}
    detail.setdefault("raw_stage", raw_stage)
    explicit_state = normalize_step_state(detail.get("step_state"))
    stored_event_type = str(event.get("event_type") or "").strip()
    if explicit_state is not None:
        event_type = f"stage.{explicit_state}"
    elif stored_event_type:
        event_type = stored_event_type[:120]
    elif level == "ERROR":
        event_type = "stage.failed"
    else:
        message = str(event.get("message") or "")
        if raw_stage in {"queued", "running"}:
            event_type = "run.queued" if raw_stage == "queued" else "run.running"
        elif any(marker in message for marker in ("跳过", "无需", "暂时无法")):
            event_type = "stage.skipped"
        elif raw_stage.endswith("_result"):
            event_type = (
                "stage.failed"
                if level == "WARNING" or any(marker in message for marker in ("失败", "异常", "未完成"))
                else "stage.success"
            )
        elif raw_stage == "complete":
            event_type = "stage.success"
        elif any(marker in message for marker in ("已分配", "已启用", "已完成", "已写回", "已保存")):
            event_type = "stage.success"
        else:
            event_type = "note.info"
    category, code, _ = _common._error_fields(
        event.get("message") if level == "ERROR" else None, stage=stage,
    )
    source_id = str(event["id"])
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_events')} (
            event_uuid, task_id, run_id, source_system, source_id, created_at, level,
            stage, event_type, error_category, error_code, message, detail
        ) VALUES (%s,%s,%s,'account_action_events',%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
        ON CONFLICT (source_system, source_id) DO UPDATE SET
            task_id=EXCLUDED.task_id, run_id=EXCLUDED.run_id, created_at=EXCLUDED.created_at,
            level=EXCLUDED.level, stage=EXCLUDED.stage, event_type=EXCLUDED.event_type,
            error_category=EXCLUDED.error_category,
            error_code=EXCLUDED.error_code, message=EXCLUDED.message, detail=EXCLUDED.detail
        """,
        (
            _common._uuid("event", f"account_action_events:{source_id}"), operation_task_id,
            int(run["id"]) if run else None, source_id,
            _common._legacy_account_timestamp(event.get("created_at")) or _common._now(),
            level, stage, event_type, category, code, _common._text(event.get("message"), 1600),
            _common._json(detail),
        ),
    )
    if run and event_type.startswith("stage."):
        state_value = normalize_step_state(event_type.removeprefix("stage."))
        if state_value is not None:
            cur.execute(
                f"""
                UPDATE {_common._table('operation_runs')}
                SET progress_steps=jsonb_set(progress_steps, %s, to_jsonb(%s::text), true)
                WHERE id=%s
                """,
                ([stage], state_value, int(run["id"])),
            )
            if state_value == "running":
                cur.execute(
                    f"UPDATE {_common._table('operation_runs')} SET progress_stage=%s WHERE id=%s",
                    (stage, int(run["id"])),
                )
                cur.execute(
                    f"UPDATE {_common._table('operation_tasks')} SET current_stage=%s WHERE id=%s",
                    (stage, operation_task_id),
                )


def _compat_registration_event_detail(event: dict) -> tuple[str, str, dict, str | None, str | None]:
    raw_detail = _common._decode(event.get("detail"))
    detail = dict(raw_detail) if isinstance(raw_detail, dict) else {}
    event_type = str(event.get("event_type") or "checkpoint")[:120]
    level = str(event.get("level") or "INFO").upper()
    stage = str(detail.get("stage") or detail.get("current_stage") or event.get("checkpoint") or "event")
    # D's fields are additive compatibility keys inside the existing detail JSONB.
    compatibility = {
        "stage": stage, "raw_stage": stage,
        "state_before": detail.get("state_before"),
        "state_after": detail.get("state_after"),
        "duration_ms": detail.get("duration_ms"),
        "wait_reason": detail.get("wait_reason"),
        "error": detail.get("error"),
    }
    detail.update(compatibility)
    error_value = compatibility["error"]
    if isinstance(error_value, dict):
        error_value = error_value.get("message") or error_value.get("code") or str(error_value)
    error_value = str(error_value or "").strip() or (str(event.get("message") or "").strip() if level == "ERROR" else "")
    return normalize_stage(stage), event_type, detail, error_value or None, level


def _project_registration_fact_events(cur, batch_id: int) -> int:
    """Project B facts for one registration batch; absent tables are tolerated."""
    source_system = ""
    source_id = ""
    cur.execute(
        f"SELECT source_system, source_id FROM {_common._table('operation_batches')} WHERE id=%s",
        (int(batch_id),),
    )
    batch = cur.fetchone()
    if not batch or str(batch.get("source_system") or "") != "registration_batches":
        return 0
    source_id = str(batch.get("source_id") or "")
    cur.execute("SELECT to_regclass(%s) AS name", (f"{_common._schema_name()}.registration_events",))
    if not cur.fetchone()["name"]:
        return 0
    # B's tables are read-only inputs here.  The legacy batch_id remains the
    # only selector, so unrelated batches are never scanned or updated.
    cur.execute(
        f"""
        SELECT e.*, rr.job_id AS run_job_id
        FROM {_common._table('registration_events')} e
        LEFT JOIN {_common._table('registration_runs')} rr ON rr.id=e.run_id
        LEFT JOIN {_common._table('registration_attempts')} a ON a.id=e.attempt_id
        LEFT JOIN {_common._table('registration_jobs')} direct_job
          ON direct_job.id=COALESCE(e.job_id, rr.job_id)
        LEFT JOIN {_common._table('registration_jobs')} root_job
          ON root_job.id=COALESCE(a.root_job_id, a.source_root_job_id)
        WHERE COALESCE(direct_job.batch_id, root_job.batch_id)=%s
        ORDER BY e.created_at, e.id
        """,
        (source_id,),
    )
    events = [dict(raw) for raw in cur.fetchall()]
    if not events:
        return 0
    attempt_ids = sorted({int(event["attempt_id"]) for event in events})
    tasks = {}
    for offset in range(0, len(attempt_ids), 1000):
        cur.execute(
            f"""
            SELECT DISTINCT ON (t.attempt_id) t.attempt_id, t.id
            FROM {_common._table('operation_tasks')} t
            WHERE t.attempt_id=ANY(%s::bigint[])
            ORDER BY t.attempt_id, CASE WHEN t.task_type='registration' THEN 0 ELSE 1 END, t.id DESC
            """,
            (attempt_ids[offset:offset + 1000],),
        )
        tasks.update((int(row["attempt_id"]), int(row["id"])) for row in cur.fetchall())
    # Preserve the historical job lookup, including a missing/unattributed Run.
    # Do not use task.last_run_id or limit the lookup to the selected Task.
    job_ids = sorted({str(job_id) for event in events
                      if int(event["attempt_id"]) in tasks
                      and (job_id := event.get("job_id") or event.get("run_job_id")) is not None})
    runs = {}
    for offset in range(0, len(job_ids), 1000):
        cur.execute(
            f"""
            SELECT DISTINCT ON (source_id) source_id, id
            FROM {_common._table('operation_runs')}
            WHERE source_system='registration_jobs' AND source_id=ANY(%s::text[])
            ORDER BY source_id, id DESC
            """,
            (job_ids[offset:offset + 1000],),
        )
        runs.update((str(row["source_id"]), int(row["id"])) for row in cur.fetchall())
    projected = 0
    for event in events:
        task_id = tasks.get(int(event["attempt_id"]))
        if task_id is None:
            continue
        job_id = event.get("job_id") or event.get("run_job_id")
        event_run_id = runs.get(str(job_id)) if job_id is not None else None
        # registration_events 可能来自旧导出，缺少 job/run 关联时只能保留
        # 未知归属；不能把迟到事件借当前 task.last_run_id 伪装成当前 Run。
        # 否则历史线路的回调会在下一次执行中显示为当前步骤事实。
        stage, event_type, detail, error, level = _compat_registration_event_detail(event)
        category, code, _ = _common._error_fields(error, stage=stage, task_type="registration")
        source_event_id = str(event.get("event_uuid") or event.get("id"))
        cur.execute(
            f"""
            INSERT INTO {_common._table('operation_events')} AS current_event (
                event_uuid, task_id, run_id, source_system, source_id, created_at, level,
                stage, event_type, error_category, error_code, message, detail
            ) VALUES (%s,%s,%s,'registration_events',%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
            ON CONFLICT (source_system, source_id) DO UPDATE SET
                task_id=EXCLUDED.task_id, run_id=EXCLUDED.run_id, created_at=EXCLUDED.created_at,
                level=EXCLUDED.level, stage=EXCLUDED.stage, event_type=EXCLUDED.event_type,
                error_category=EXCLUDED.error_category, error_code=EXCLUDED.error_code,
                message=EXCLUDED.message, detail=EXCLUDED.detail
            WHERE (current_event.task_id, current_event.run_id, current_event.created_at,
                   current_event.level, current_event.stage, current_event.event_type,
                   current_event.error_category, current_event.error_code,
                   current_event.message, current_event.detail)
              IS DISTINCT FROM
                  (EXCLUDED.task_id, EXCLUDED.run_id, EXCLUDED.created_at,
                   EXCLUDED.level, EXCLUDED.stage, EXCLUDED.event_type,
                   EXCLUDED.error_category, EXCLUDED.error_code,
                   EXCLUDED.message, EXCLUDED.detail)
            """,
            (
                _common._uuid("event", f"registration_events:{source_event_id}"), task_id, event_run_id,
                source_event_id, event.get("created_at") or _common._now(), level, stage, event_type,
                category, code, _common._text(event.get("message") or error or event_type, 1600), _common._json(detail),
            ),
        )
        projected += 1
    return projected
