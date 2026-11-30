"""邮箱列表按完整地址一次归并账号和历史，不沿任务链扩散成功事实。"""
from core.storage import postgres as pg, records as store


def normalized_sql(expression: str) -> str:
    return f"LOWER(BTRIM(COALESCE({expression},'')))"


def original_sql(expression: str) -> str:
    return normalized_sql(f"SPLIT_PART(SPLIT_PART(COALESCE({expression},''),'----',1),'====',1)")


def listing_ctes(conn) -> str:
    """生成集合查询；旧注册表尚未建立时只使用已有邮箱与账号事实。"""
    accounts = pg.qualified(store.ACCOUNTS.name)
    jobs = pg.qualified(store.JOBS.name)
    sync = pg.qualified(store.EMAIL_SERVICE_SYNC.name)
    optional = {name: pg.qualified(name) for name in ("registration_attempts", "registration_events")}
    with conn.cursor() as cur:
        cur.execute("SELECT name,to_regclass(name) IS NOT NULL AS present FROM unnest(%s::text[]) names(name)",
                    (list(optional.values()),))
        present = {row["name"] for row in cur.fetchall() if row["present"]}
    attempt_present = optional["registration_attempts"] in present
    event_present = attempt_present and optional["registration_events"] in present
    current = normalized_sql("a.email")
    original = original_sql("a.data->>'original_email_line'")
    job_address = normalized_sql("j.email")
    existing_current = normalized_sql("existing.email")
    existing_original = original_sql("existing.data->>'original_email_line'")
    ctes = [
        f"""account_identities AS MATERIALIZED (
            SELECT a.id,{current} AS address,TRUE AS current_match,
                   COALESCE(a.account_status_text,'active') AS account_status FROM {accounts} a
            WHERE {current}<>''
            UNION ALL
            SELECT a.id,{original} AS address,FALSE AS current_match,
                   COALESCE(a.account_status_text,'active') AS account_status FROM {accounts} a
            WHERE {original}<>''
        )""",
        """selected_accounts AS (
            SELECT DISTINCT ON (address) id,address,current_match,account_status
            FROM account_identities ORDER BY address,current_match DESC,id DESC
        )""",
        f"""job_bindings AS MATERIALIZED (
            SELECT j.id,j.attempt_id,{job_address} AS address,j.account_id
            FROM {jobs} j
            LEFT JOIN {accounts} existing ON existing.id=j.account_id
            WHERE j.account_id IS NOT NULL AND {job_address}<>''
              AND (existing.id IS NULL OR {existing_current}={job_address}
                   OR {existing_original}={job_address})
        )""",
    ]
    facts = ["SELECT address,account_id FROM job_bindings"]
    if attempt_present:
        attempts = optional["registration_attempts"]
        attempt_address = normalized_sql("t.email")
        snapshot_address = normalized_sql("t.email_snapshot")
        # 缺少精确 Job/Event 时，只接受两个身份字段一致且未出现其他地址的旧检查点。
        ctes.append(f"""attempt_job_addresses AS (
            SELECT j.attempt_id,MIN({job_address}) AS first_address,MAX({job_address}) AS last_address
            FROM {jobs} j WHERE j.attempt_id IS NOT NULL AND {job_address}<>''
            GROUP BY j.attempt_id
        )""")
        ctes.append(f"""unambiguous_attempts AS MATERIALIZED (
            SELECT t.id,{attempt_address} AS address,t.account_id,
                   (t.local_account_state IN ('token_obtained','persisted')
                    OR t.checkpoint IN ('token_obtained','core_persisted','postprocessing','completed','registered'))
                   AS has_success
            FROM {attempts} t
            LEFT JOIN attempt_job_addresses ja ON ja.attempt_id=t.id
            LEFT JOIN {accounts} existing ON existing.id=t.account_id
            WHERE {attempt_address}<>'' AND
                  ({snapshot_address}='' OR {snapshot_address}={attempt_address})
              AND (ja.attempt_id IS NULL
                   OR (ja.first_address={attempt_address} AND ja.last_address={attempt_address}))
              AND (existing.id IS NULL OR {existing_current}={attempt_address}
                   OR {existing_original}={attempt_address})
        )""")
        facts.append("SELECT address,account_id FROM unambiguous_attempts WHERE has_success")
    if event_present:
        event_address = normalized_sql("e.detail->>'email'")
        ctes.append(f"""event_bindings AS (
            SELECT COALESCE(NULLIF({event_address},''),NULLIF({job_address},''),u.address) AS address,
                   CASE WHEN e.detail->>'account_id' ~ '^[1-9][0-9]{{0,17}}$'
                        THEN (e.detail->>'account_id')::bigint
                        ELSE COALESCE(j.account_id,u.account_id) END AS account_id
            FROM {optional['registration_events']} e
            LEFT JOIN {jobs} j ON j.id=e.job_id
            LEFT JOIN unambiguous_attempts u ON u.id=e.attempt_id
            WHERE e.event_type='core_persisted'
        )""")
        facts.append("SELECT address,account_id FROM event_bindings WHERE address IS NOT NULL AND address<>''")
    facts.append(f"""SELECT {normalized_sql('s.address_norm')} AS address,NULL::bigint AS account_id
        FROM {sync} s WHERE s.kind='import' AND s.data->>'as_registered'='true'
                           AND s.state IN ('local_only','delivered')""")
    ctes.extend([
        "registration_facts AS (" + " UNION ALL ".join(facts) + ")",
        f"""address_history AS (
            SELECT f.address,TRUE AS has_success,
                   BOOL_OR(f.account_id IS NOT NULL AND existing.id IS NULL) AS account_deleted
            FROM registration_facts f LEFT JOIN {accounts} existing ON existing.id=f.account_id
            GROUP BY f.address
        )""",
    ])
    return "WITH " + ",\n".join(ctes)


def usage_state_sql(pool_alias="p", account_alias="a", history_alias="h") -> str:
    """标签和筛选共享 CASE，避免筛选结果出现另一种使用状态。"""
    p, a, h = pool_alias, account_alias, history_alias
    return f"""CASE
        WHEN {a}.id IS NOT NULL AND {a}.current_match THEN 'bound'
        WHEN {a}.id IS NOT NULL THEN 'replaced'
        WHEN COALESCE({h}.account_deleted,FALSE) THEN 'account_deleted'
        WHEN COALESCE({h}.has_success,FALSE)
             OR NULLIF(BTRIM({p}.data->>'access_token'),'') IS NOT NULL THEN 'registered_unbound'
        WHEN {p}.status='used' THEN 'used_unbound'
        ELSE COALESCE(NULLIF({p}.status,''),'available') END"""
