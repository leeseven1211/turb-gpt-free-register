"""注册批次本地停止标记的集合更新，运行中的资源由原 Worker 收尾。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from core.storage import postgres, records


def retained_sources(addresses: list[str]) -> dict[str, str]:
    """旧 Job 缺来源时一次读取各本地归属，再按原解析优先级纯内存选择。"""
    from core.email import provider
    from core.storage.email.local_inventory import TABLES
    from core.storage.email import provider_orders

    emails = sorted({str(value or "").strip().lower() for value in addresses if str(value or "").strip()})
    if not emails:
        return {}
    records.init()
    provider_orders.init()
    pools = [
        f"SELECT lower(email) AS email,%s::text AS source,{index + 3} AS priority,id "
        f"FROM {records._qualified(table)} WHERE lower(email)=ANY(%s)"
        for index, table in enumerate(TABLES.values())
    ]
    params = []
    for source in TABLES:
        params.extend((source, emails))
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"""SELECT address_norm AS email,source,0 AS priority,id
            FROM {records._qualified(records.EMAIL_ADDRESS_ALLOCATIONS)}
            WHERE address_norm=ANY(%s) AND split_part(address_norm,'@',1) LIKE '%%+%%'
            UNION ALL SELECT lower(email),email_source,1,id FROM {records._qualified(records.ACCOUNTS)}
            WHERE lower(email)=ANY(%s)
            UNION ALL SELECT address_norm,source,2,id FROM {records._qualified(records.LOCAL_EMAIL_CLAIMS)}
            WHERE address_norm=ANY(%s)
            UNION ALL {' UNION ALL '.join(pools)}""", (emails, emails, emails, *params))
        rows = list(cur.fetchall())
        cur.execute(f"""SELECT lower(email) AS email,min(provider) AS source
            FROM {postgres.qualified('mail_provider_orders')} WHERE lower(email)=ANY(%s)
            GROUP BY lower(email) HAVING count(DISTINCT provider)=1""", (emails,))
        durable = {row["email"]: row["source"] for row in cur.fetchall()}
    candidates = {}
    latest_account_ids = {}
    for row in rows:
        if row["priority"] == 1:
            latest_account_ids[row["email"]] = max(latest_account_ids.get(row["email"], 0), int(row["id"]))
    for row in rows:
        if row["priority"] == 1 and int(row["id"]) != latest_account_ids[row["email"]]:
            continue
        raw = str(row["source"] or "").strip()
        if row["priority"] == 1:
            raw = raw.replace(";", ",").replace("|", ",").split(",", 1)[0].strip()
        try:
            source = provider.validate_email_source(raw)
        except ValueError:
            continue
        candidates.setdefault(row["email"], []).append((row["priority"], -int(row["id"]), source))
    getters = []
    for source, module_name in (
        ("gptmail", "core.email.gptmail.client"), ("cloudflare", "core.email.cloudflare.client"),
        ("email_butler", "core.email.email_butler.client"), ("mailnest", "core.email.mailnest.client"),
        ("cloudmail", "core.email.cloudmail.client"), ("remail", "core.email.remail.client"),
    ):
        module = __import__(module_name, fromlist=["get_account_context"])
        getters.append((source, module.get_account_context))
    result = {}
    for email in emails:
        if email in candidates:
            result[email] = min(candidates[email])[2]
            continue
        source = provider._EMAIL_SOURCE_HINTS.get(email) or durable.get(email)
        if source:
            result[email] = source
            continue
        source = next((name for name, getter in getters if getter(email)), None)
        if not source:
            from config import email as email_config

            domain = str(email_config.EMAIL_DOMAIN or "").lower().strip()
            source = "cloudflare_domain" if domain and domain != "-" and email.endswith("@" + domain) else provider.parse_email_sources()[0]
        result[email] = source
    return result


def request_stops(job_ids: list[int], *, active_job_ids: set[int], now_iso: str) -> dict[int, dict]:
    if not job_ids:
        return {}
    from core.storage import registration
    from core.operations.diagnostics.adapters.registration import registration_observation
    from core.storage.operations import common, permits, projection, schema
    from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur
    from core.storage.registration.bulk_submission import _json

    records.init()
    registration.init()
    schema.init_operation_schema()
    permits.ensure_tables()
    with records.transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(f"""SELECT DISTINCT task.batch_id FROM {common._table('operation_tasks')} task
                JOIN {common._table('operation_runs')} run ON run.task_id=task.id
                WHERE run.source_system='registration_jobs' AND run.source_id=ANY(%s)
                  AND task.batch_id IS NOT NULL
                UNION SELECT batch.id FROM {common._table('operation_batches')} batch
                JOIN {records._qualified(records.JOBS)} job ON job.batch_id=batch.source_id
                WHERE batch.source_system='registration_batches' AND job.id=ANY(%s)""",
                ([str(ident) for ident in job_ids], job_ids))
            batches = sorted(row["batch_id"] for row in cur.fetchall())
            cur.execute(f"""INSERT INTO {common._table('operation_projection_queue')}
                (batch_id,reason,source_system,status,requested_at,available_at)
                SELECT id,'registration_job_updated','registration_jobs','queued',now(),now()
                FROM {common._table('operation_batches')} WHERE id=ANY(%s) ORDER BY id
                ON CONFLICT (batch_id) DO NOTHING""", (batches,))
            _mapped_result = _mapped.operation(
                cur,
                _mapped.select(_mapped.Queue.batch_id)
                .where(_mapped.any_values(_mapped.Queue.batch_id, batches))
                .order_by(_mapped.Queue.batch_id)
                .with_for_update(),
            )
            _mapped_result.fetchall()
            _mapped_result = _mapped.operation(
                cur,
                _mapped.select(_mapped.Batch.id)
                .where(_mapped.any_values(_mapped.Batch.id, batches))
                .order_by(_mapped.Batch.id)
                .with_for_update(key_share=True),
            )
            _mapped_result.fetchall()
            _mapped_result = _mapped.registration(
                cur,
                _mapped.select(*_mapped.columns(_mapped.Job))
                .where(_mapped.any_values(_mapped.Job.id, job_ids))
                .order_by(_mapped.Job.id)
                .with_for_update(),
            )
            rows = [records.merge_row(records.JOBS, row) for row in _mapped_result.fetchall()]
        by_id = {int(row["id"]): row for row in rows}
        live = [ident for ident, row in by_id.items()
                if row.get("status") in ("running", "stopping") and ident in active_job_ids]
        orphaned = [ident for ident, row in by_id.items()
                    if row.get("status") in ("running", "stopping") and ident not in active_job_ids]
        changed = {}
        if live:
            changed.update({int(row["id"]): row for row in records.patch_rows_where_returning(
                records.JOBS, changes={"status": "stopping", "error_message": "用户手动停止中"},
                where="id=ANY(%s) AND status='running'", params=(live,), conn=conn,
            )})
        if orphaned:
            stopped = records.patch_rows_where_returning(
                records.JOBS, changes={
                    "status": "stopped", "completed_at": now_iso, "error_message": "用户手动停止（任务实例不存在）",
                },
                where="id=ANY(%s) AND status IN ('running','stopping')", params=(orphaned,), conn=conn,
            )
            changed.update({int(row["id"]): row for row in stopped})
            # 无实例的旧执行必须与 Job 同事务收口，避免残留活动 Run 永久阻断原身份重跑。
            # 只匹配本次停止 Job 的原 Attempt，其他执行及已完成回执保持原状。
            # Web 与 Worker 分进程时，以未释放许可保护已开始的 Run，由原 Worker 收尾。
            stopped_ids = sorted(int(row["id"]) for row in stopped)
            with conn.cursor() as cur:
                for offset in range(0, len(stopped_ids), 500):
                    cur.execute(f"""UPDATE {postgres.qualified('registration_runs')} run
                        SET status='stopped',completed_at=%s,heartbeat_at=%s,
                            error_code='user.interrupted',error_message=job.data->>'error_message'
                        FROM {records._qualified(records.JOBS)} job
                        WHERE job.id=ANY(%s) AND job.status='stopped'
                          AND run.job_id=job.id AND run.attempt_id=job.attempt_id
                          AND (run.status='queued' OR run.status='running' AND NOT EXISTS (
                              SELECT 1 FROM {postgres.qualified('operation_execution_permits')} permit
                              WHERE permit.execution_key='registration_job:' || job.id::text
                                AND permit.released_at IS NULL))""",
                        (now_iso, now_iso, stopped_ids[offset:offset + 500]))
        for ident, row in by_id.items():
            if ident in changed:
                row.update(changed[ident])
            row["_stop_changed"] = ident in changed
        # Keep the compatibility Task/Run projection coherent in the same
        # transaction without reopening per-Job read/write boundaries.
        if changed:
            with conn.cursor() as cur:
                emails = sorted({str(row.get("email") or "").strip().lower() for row in changed.values()
                                 if row.get("email")})
                account_ids = sorted({int(row["account_id"]) for row in changed.values() if row.get("account_id")})
                account_rows = _mapped.registration(
                    cur,
                    _mapped.select(*_mapped.columns(_mapped.Account)).where(_mapped.or_(
                        _mapped.any_values(_mapped.Account.id, account_ids),
                        _mapped.any_values(_mapped.func.lower(_mapped.Account.email, type_=_mapped.Text), emails),
                    )).order_by(_mapped.Account.id.desc()),
                ).fetchall()
                accounts = [records.merge_row(records.ACCOUNTS, row) for row in account_rows]
                by_account = {row["id"]: row for row in accounts}
                by_email = {str(row.get("email") or "").strip().lower(): row for row in accounts}
                from core.storage.registration.batch_stop_projection import ensure_missing

                batches = sorted(set(batches) | ensure_missing(cur, list(changed.values()), accounts))
                cur.execute(f"""SELECT run.id AS run_id,run.source_id,task.id AS task_id,task.task_type,
                           attempt.target_status,attempt.remote_identity_state,attempt.remote_account_state
                    FROM {common._table('operation_runs')} run
                    JOIN {common._table('operation_tasks')} task ON task.id=run.task_id
                    LEFT JOIN {common._table('registration_attempts')} attempt ON attempt.id=task.attempt_id
                    WHERE run.source_system='registration_jobs' AND run.source_id=ANY(%s)""",
                    ([str(ident) for ident in sorted(changed)],))
                facts = []
                for selected in cur.fetchall():
                    job = by_id[int(selected["source_id"])]
                    account = by_account.get(job.get("account_id")) or by_email.get(
                        str(job.get("email") or "").strip().lower())
                    state = dict(selected) if selected.get("target_status") else common._account_state(account)
                    category, code, message = common._error_fields(
                        job.get("error_message"), stage=str(job.get("progress_stage") or ""),
                        task_type=selected["task_type"], task_status=common._status(job.get("status")),
                    )
                    facts.append({
                        "run_id": selected["run_id"], "task_id": selected["task_id"],
                        "error_category": category, "error_code": code, "error_message": message,
                        "next_actions": projection._next_registration_actions(
                            job, account, state["target_status"],
                            remote_identity_state=state["remote_identity_state"],
                            remote_account_state=state["remote_account_state"],
                        ),
                    })
                for offset in range(0, len(facts), 500):
                    payload = _json(facts[offset:offset + 500])
                    cur.execute(f"""UPDATE {common._table('operation_runs')} run
                    SET status=job.status,
                        completed_at=CASE WHEN job.status='stopped' THEN %s::timestamptz ELSE run.completed_at END,
                        error_message=f.error_message,error_category=f.error_category,error_code=f.error_code
                    FROM {records._qualified(records.JOBS)} job,
                         jsonb_to_recordset(%s::jsonb) f(run_id bigint,error_message text,error_category text,error_code text)
                    WHERE run.id=f.run_id AND run.source_id=job.id::text
                    RETURNING run.id,run.status,run.diagnostic_revision""", (now_iso, payload))
                    stopped_observation = registration_observation(None, status="stopped")
                    write_terminal_run_diagnostics_cur(
                        cur, observations={row["id"]: stopped_observation for row in cur.fetchall()
                                           if row["status"] == "stopped" and row["diagnostic_revision"] == 0},
                        source_systems=("registration_jobs",), include_legacy=False,
                    )
                    cur.execute(f"""UPDATE {common._table('operation_tasks')} task
                    SET status=run.status,completed_at=run.completed_at,error_message=f.error_message,
                        error_category=f.error_category,error_code=f.error_code,next_actions=f.next_actions,updated_at=now()
                    FROM {common._table('operation_runs')} run,
                         jsonb_to_recordset(%s::jsonb) f(run_id bigint,task_id bigint,error_message text,
                             error_category text,error_code text,next_actions jsonb)
                    WHERE task.last_run_id=run.id AND run.id=f.run_id AND task.id=f.task_id""", (payload,))
                cur.execute(f"""WITH dirty AS (
                    INSERT INTO {common._table('operation_projection_queue')} AS queue
                        (batch_id,reason,source_system,status,requested_at,available_at)
                    SELECT id,'registration_job_updated','registration_jobs','queued',now(),now()
                    FROM {common._table('operation_batches')} WHERE id=ANY(%s) ORDER BY id
                    ON CONFLICT (batch_id) DO UPDATE SET requested_at=now(),updated_at=now(),
                        status=CASE WHEN queue.status='running' THEN 'running' ELSE 'queued' END,
                        dirty=queue.status='running',
                        available_at=CASE WHEN queue.status='running' THEN queue.available_at ELSE now() END,
                        completed_at=CASE WHEN queue.status='running' THEN queue.completed_at END,
                        last_error=CASE WHEN queue.status='running' THEN queue.last_error END
                    RETURNING batch_id
                ) UPDATE {common._table('operation_batches')} batch
                  SET projection_status=CASE WHEN batch.projection_status='running' THEN 'running' ELSE 'queued' END,
                      projection_requested_at=now(),projection_next_retry_at=NULL,
                      projection_error=CASE WHEN batch.projection_status='running' THEN batch.projection_error END
                  FROM dirty WHERE batch.id=dirty.batch_id""", (batches,))
        return by_id
