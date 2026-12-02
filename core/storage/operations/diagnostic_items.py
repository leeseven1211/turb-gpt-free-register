"""固定 Task/Run 的诊断明细分页；JSON 展开和计数留在数据库。"""
from core.storage.operations import common, schema
from core.storage.task_query_context import task_read_connection

_MAX_ID = 2**63 - 1


def _task_result_rows() -> str:
    # 仅展开与请求页相交的存储页；完整页只参与长度统计，不传回应用层。
    return """pages AS MATERIALIZED (
        SELECT page.key::numeric AS ordinal, page.value AS items, jsonb_array_length(page.value) AS size
        FROM selected, jsonb_each(CASE WHEN jsonb_typeof(summary->'item_pages')='object'
                                      THEN summary->'item_pages' ELSE '{}'::jsonb END) page
        WHERE page.key ~ '^[0-9]+$' AND jsonb_typeof(page.value)='array'
    ), ranges AS (
        SELECT *, COALESCE(sum(size) OVER (ORDER BY ordinal ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING),0)::bigint AS start
        FROM pages
    ), item_count AS (SELECT COALESCE(sum(size),0)::bigint AS total FROM pages),
    page_items AS (
        SELECT start+position AS ordinal, items->position::integer AS item
        FROM ranges CROSS JOIN bounds,
        LATERAL generate_series(GREATEST(0::bigint,bounds.page_offset-start),
                                LEAST(size::bigint-1,bounds.page_offset+bounds.page_limit-1-start)) position
        WHERE start < bounds.page_offset+bounds.page_limit AND start+size > bounds.page_offset
        ORDER BY ordinal LIMIT (SELECT page_limit FROM bounds)
    )"""


def _saved_id_sql(expression: str) -> str:
    # 先验证规范十进制再转换，损坏的旧 JSON 不会让整页查询失败。
    return (f"CASE WHEN {expression} ~ '^[1-9][0-9]{{0,18}}$' THEN "
            f"CASE WHEN ({expression})::numeric <= {_MAX_ID} THEN ({expression})::bigint END END")


def _team_fixed_rows() -> str:
    run_id = _saved_id_sql("(run_data->>(slot.name||'_run_id'))")
    task_id = _saved_id_sql("(run_data->>(slot.name||'_task_id'))")
    return f"""fixed_team AS MATERIALIZED (
        SELECT slot.ordinal, jsonb_build_object('task_id',child.task_id::text,'run_id',child.id::text,
            'task_type',child_task.task_type,'status',child.status,
            'error_code',COALESCE(child.result_summary->>'cause_code',child.result_summary->>'error_code',child.error_code)) AS item
        FROM selected CROSS JOIN (VALUES (1,'identity'),(2,'invite'),(3,'accept')) slot(ordinal,name)
        JOIN {common._table('operation_runs')} child ON child.id=({run_id}) AND child.task_id=({task_id})
        JOIN {common._table('operation_tasks')} child_task ON child_task.id=child.task_id
        WHERE selected.source_system='team_management'
          AND child.source_system='team_management' AND child_task.source_system='team_management'
          AND child_task.parent_task_id=selected.task_id
          AND ((slot.name='identity' AND child_task.task_type=selected.task_type
                AND child.data->>'coordinator_run_id'=selected.run_id::text
                AND NOT EXISTS (SELECT 1 FROM (VALUES ('team_id'),('probe_id')) identity_key(name)
                    WHERE NULLIF(run_data->>identity_key.name,'') IS NOT NULL
                      AND (child.data->>identity_key.name) IS DISTINCT FROM (run_data->>identity_key.name)))
            OR (slot.name IN ('invite','accept') AND selected.task_type='team_join'
                AND child_task.task_type='team_'||slot.name
                AND child.data->>'parent_run_id'=selected.run_id::text
                AND NOT EXISTS (SELECT 1 FROM (VALUES ('team_id'),('invitation_id'),('intent_fence')) fence_key(name)
                    WHERE run_data->>fence_key.name IS NULL
                       OR (child.data->>fence_key.name) IS DISTINCT FROM (run_data->>fence_key.name))))
    )"""


def _child_rows() -> str:
    # 兼容旧补全摘要的命名引用；只使用该 Run 保存的事实，不追随子 Task 的最新 Run。
    return _team_fixed_rows() + """, base AS MATERIALIZED (
        SELECT array_item.ordinality::bigint AS ordinal,
               CASE WHEN jsonb_typeof(array_item.value)='object' THEN array_item.value
                    ELSE jsonb_build_object('task_id',array_item.value) END AS item
        FROM selected, jsonb_array_elements(CASE WHEN jsonb_typeof(summary->'child_tasks')='array'
                    THEN summary->'child_tasks' ELSE '[]'::jsonb END) WITH ORDINALITY array_item
        WHERE jsonb_typeof(array_item.value) IN ('object','number','string')
        UNION ALL
        SELECT row_number() OVER (ORDER BY object_item.key),
               CASE WHEN jsonb_typeof(object_item.value)='object' THEN object_item.value
                    ELSE jsonb_build_object('task_id',object_item.value) END
        FROM selected, jsonb_each(CASE WHEN jsonb_typeof(summary->'child_tasks')='object'
                    THEN summary->'child_tasks' ELSE '{}'::jsonb END) object_item
        WHERE jsonb_typeof(object_item.value) IN ('object','number','string')
    ), named AS MATERIALIZED (
        SELECT entry.ordinal, jsonb_build_object('task_type',entry.task_type) || (summary->entry.key) AS item
        FROM selected CROSS JOIN (VALUES (1,'refresh_token','token_refresh'),(2,'refresh_at','token_refresh'),
            (3,'account_setup','account_setup_retry'),(4,'codex','codex_retry')) entry(ordinal,key,task_type)
        WHERE jsonb_typeof(summary->entry.key)='object' AND summary->entry.key->>'task_id' IS NOT NULL
    ), combined AS MATERIALIZED (
        SELECT 0 AS section, ordinal, item FROM base
        UNION ALL
        SELECT 1, ordinal, item FROM named n WHERE NOT EXISTS
            (SELECT 1 FROM base b WHERE b.item->>'task_id'=n.item->>'task_id') AND NOT EXISTS
            (SELECT 1 FROM named earlier WHERE earlier.ordinal<n.ordinal AND earlier.item->>'task_id'=n.item->>'task_id')
    ), saved_children AS (
        SELECT section, ordinal, CASE WHEN item->>'task_id'=summary->'child_result'->>'task_id'
            THEN item || jsonb_build_object('status',summary->'child_status') || (summary->'child_result') ELSE item END AS item
        FROM combined CROSS JOIN selected
        UNION ALL
        SELECT 2, 0, jsonb_build_object('status',summary->'child_status') || (summary->'child_result')
        FROM selected WHERE jsonb_typeof(summary->'child_result')='object'
            AND summary->'child_result'->>'task_id' IS NOT NULL AND NOT EXISTS
            (SELECT 1 FROM combined WHERE item->>'task_id'=summary->'child_result'->>'task_id')
    ), visible_saved AS (
        -- Team 协调父沿固定 slot 读取；它复制的子摘要可能包含孙任务，不属于本父直接明细。
        SELECT section,ordinal,item FROM saved_children CROSS JOIN selected
        WHERE selected.source_system<>'team_management'
           OR selected.task_type NOT IN ('team_probe','team_sync','team_reverify','team_join')
    ), children AS (
        SELECT section,ordinal,item FROM visible_saved
        UNION ALL
        SELECT 3,fixed.ordinal,fixed.item FROM fixed_team fixed WHERE NOT EXISTS
            (SELECT 1 FROM visible_saved saved WHERE saved.item->>'task_id'=fixed.item->>'task_id'
                                                   AND saved.item->>'run_id'=fixed.item->>'run_id')
    ), item_count AS (SELECT count(*) AS total FROM children), page_items AS (
        SELECT row_number() OVER (ORDER BY section,ordinal) AS ordinal,item FROM children
        ORDER BY section,ordinal OFFSET (SELECT page_offset FROM bounds) LIMIT (SELECT page_limit FROM bounds)
    )"""


def read_item_page(task_id: int, run_id: int, *, kind: str, offset: int = 0, limit: int = 25) -> dict:
    if kind not in {'task_results', 'child_runs'}:
        raise ValueError('明细类型必须是 task_results 或 child_runs')
    if type(offset) is not int or type(limit) is not int or not 0 <= offset <= _MAX_ID - 100 or not 1 <= limit <= 100:
        raise ValueError('offset 必须为非负整数，limit 必须在 1 到 100 之间')
    if not 1 <= task_id <= _MAX_ID or not 1 <= run_id <= _MAX_ID:
        raise LookupError('执行实例不存在')
    rows = _task_result_rows() if kind == 'task_results' else _child_rows()
    with task_read_connection(common._connect, schema.init_operation_schema) as conn, conn.cursor() as cur:
        cur.execute(f"""WITH selected AS MATERIALIZED (
            SELECT r.result_summary AS summary,r.data AS run_data,r.id AS run_id,r.task_id,t.task_type,t.source_system
            FROM {common._table('operation_runs')} r JOIN {common._table('operation_tasks')} t ON t.id=r.task_id
            WHERE r.id=%s AND r.task_id=%s
        ), bounds AS (SELECT %s::bigint AS page_offset,%s::integer AS page_limit), {rows}
        SELECT EXISTS(SELECT 1 FROM selected) AS found, item_count.total,
               COALESCE((SELECT jsonb_agg(item ORDER BY ordinal) FROM page_items),'[]'::jsonb) AS items
        FROM item_count""", (run_id, task_id, offset, limit))
        result = cur.fetchone()
    if not result['found']:
        raise LookupError('执行实例不存在')
    total = int(result['total'])
    items = result['items']
    next_offset = offset + len(items)
    return {'items': items, 'total': total, 'offset': offset,
            'next_offset': next_offset if items and next_offset < total else None}
