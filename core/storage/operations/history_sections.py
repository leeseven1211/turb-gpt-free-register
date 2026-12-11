"""历史记录的证据关联、各表快照和有界读取。"""
from __future__ import annotations

from dataclasses import dataclass

from core.storage.operations.common import _table as table
from core.storage.operations.history_candidates import _ids


def _primary_event_versions(cur, task_ids):
    """仅按已保存的四个主证据编号查询实表，同时核对事件的 Task 和 Run 归属。"""
    cur.execute(f"""SELECT e.id, e.xmin::text AS version
        FROM {table('operation_runs')} r
        CROSS JOIN generate_series(0, 3) AS slot(i)
        CROSS JOIN LATERAL (SELECT (r.diagnostic #> '{{basis,evidence_tokens}}')->>slot.i AS token) ref
        JOIN {table('operation_events')} e ON e.run_id=r.id AND e.task_id=r.task_id AND e.id=CASE
            WHEN ref.token ~ '^[1-9][0-9]{{0,18}}:[0-9a-f]{{32}}$'
                AND pg_input_is_valid(split_part(ref.token, ':', 1), 'bigint')
            THEN split_part(ref.token, ':', 1)::bigint END
        WHERE r.task_id=ANY(%s) AND r.diagnostic IS NOT NULL""", (task_ids,))
    return {row['id']: row['version'] for row in cur.fetchall()}


def _crossed_task_ids(cur, task_ids, event_ids, partial):
    """Two independent FKs can disagree in legacy data. Preserve both owners of such a row."""
    if not task_ids:
        return set()
    runs = table('operation_runs')
    run_scope = f"SELECT id FROM {runs} WHERE task_id=ANY(%s)"
    event_scope = 'child.id=ANY(%s)'
    params = [event_ids]
    if not partial:
        event_scope += f' OR child.run_id IN ({run_scope})'
        params.append(task_ids)
    relations = [('operation_events', 'run_id', event_scope)]
    if not partial:
        for relation, column in (('operation_batch_items', 'run_id'),):
            relations.append((relation, column, f'child.task_id=ANY(%s) OR child.{column} IN ({run_scope})'))
            params.extend((task_ids, task_ids))
    selects = [
        f"""SELECT unnest(ARRAY[child.task_id,r.task_id]) AS id FROM {table(relation)} child
            JOIN {runs} r ON r.id=child.{column}
            WHERE ({scope}) AND child.task_id<>r.task_id""" for relation, column, scope in relations
    ]
    cur.execute(' UNION '.join(selects), params)
    return set(_ids(cur.fetchall())).intersection(task_ids)


@dataclass(frozen=True)
class Section:
    relation: str
    where: str
    params: tuple
    keys: tuple = ('id',)

    def version_sql(self):
        if self.relation == 'operation_runs':
            return "(r.xmin::text || ':' || r.diagnostic_revision::text)"
        return 'r.xmin::text'

    def versions(self, cur, *, lock=False, limit=None):
        keys = ','.join(self.keys)
        sql = f"SELECT {keys},{self.version_sql()} AS _version FROM {table(self.relation)} r WHERE {self.where} ORDER BY {keys}"
        params = self.params
        if limit is not None:
            sql += ' LIMIT %s'
            params = (*params, limit)
        cur.execute(sql + (' FOR UPDATE OF r NOWAIT' if lock else ''), params)
        return {self.key(row): row['_version'] for row in cur.fetchall()}

    def key(self, row):
        return tuple(row[k] for k in self.keys)

    def pages(self):
        from core.storage.operations import history

        # The database returns at most one page. Its connection is returned before the first yield.
        end = None
        keys = ','.join(self.keys)
        while True:
            where = self.where
            params = self.params
            if end is not None:
                where += f" AND ({keys}) > ({','.join(['%s'] * len(end))})"
                params = (*params, *end)
            with history._database() as conn, conn.cursor() as cur:
                cur.execute(f"""WITH page AS MATERIALIZED (
                    SELECT r.*,{self.version_sql()} AS _version,octet_length(row_to_json(r)::text) AS _bytes
                    FROM {table(self.relation)} r WHERE {where} ORDER BY {keys} LIMIT %s
                ), sized AS (SELECT page.*,sum(_bytes) OVER (ORDER BY {keys}) AS _total FROM page)
                SELECT * FROM sized WHERE _total <= %s OR _total=_bytes ORDER BY {keys}""",
                            (*params, history._READ_ROWS, history._PAGE_BYTES))
                rows = cur.fetchall()
            if not rows:
                return
            end = self.key(rows[-1])
            yield rows


def _sections(task_ids, batch_ids, event_ids):
    run_scope = f"SELECT id FROM {table('operation_runs')} WHERE task_id=ANY(%s)"
    related_run = f'run_id IN ({run_scope})'
    dependency = f"""EXISTS (SELECT FROM {table('operation_tasks')} t WHERE t.id=ANY(%s)
        AND ((r.parent_source_system=t.source_system AND r.parent_source_id IN (t.source_id,t.id::text))
          OR (r.child_source_system=t.source_system AND r.child_source_id IN (t.source_id,t.id::text))))"""
    return {
        'tasks': Section('operation_tasks', 'id=ANY(%s)', (task_ids,)),
        'runs': Section('operation_runs', 'task_id=ANY(%s)', (task_ids,)),
        'events': Section('operation_events', 'id=ANY(%s) AND task_id=ANY(%s)', (event_ids, task_ids)),
        'diagnostic_revisions': Section('operation_diagnostic_revisions', related_run, (task_ids,)),
        'diagnostic_manifests': Section('operation_diagnostic_manifests', 'task_id=ANY(%s)', (task_ids,)),
        'resources': Section('operation_resources', related_run, (task_ids,)),
        'leases': Section('account_operation_leases', related_run, (task_ids,), ('run_id','account_id','resource_family')),
        'batch_items': Section('operation_batch_items', 'task_id=ANY(%s)', (task_ids,)),
        'batches': Section('operation_batches', 'id=ANY(%s)', (batch_ids,)),
        'projection_queue': Section('operation_projection_queue', 'batch_id=ANY(%s)', (batch_ids,)),
        'dependencies': Section('operation_task_dependencies', dependency, (task_ids,)),
    }
