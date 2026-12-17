"""在一个数据库快照内批量核对账号结算范围，不授予资源释放权限。"""
from collections.abc import Mapping
from contextlib import nullcontext

from . import common
from ._settlement_route_scope import _matches_snapshot, _route_index, _route_projection
from .settlement_identity import _CAPABILITIES, _RECEIPT_VERSION, _json, _thaw, _verify_domain_identity
from .settlement_resource_cleanup import _CONFIRMED_RESOURCE_RELEASE_SQL


def _prepare(check, domain, index):
    if not isinstance(check, Mapping) or not isinstance(check.get("ticket"), Mapping):
        return None
    account, family = check.get("account_id"), check.get("resource_family")
    if (type(account) is not int or not 0 < account < 2**63
            or not isinstance(family, str) or not family.strip()):
        return None
    origin = _thaw(check["ticket"])
    if (origin.get("version") != _RECEIPT_VERSION or origin.get("domain_id") != domain.domain_id
            or origin.get("operation_schema") != domain.operation_schema
            or origin.get("permit_schema") != domain.permit_schema
            or any(type(origin.get(key)) is not int or not 0 < origin[key] < 2**63
                   for key in ("task_id", "run_id"))
            or any(not origin.get(key) for key in ("task_uuid", "run_uuid", "ticket_id", "permit_id",
                                                  "execution_id", "execution_key", "owner"))):
        return None
    proof = check.get("route_proof")
    routes = _route_index(proof, origin) if proof is not None else None
    if proof is not None and (not routes or any(resource_id >= 2**63 for resource_id in routes)):
        return None
    return ({"idx": index, "ticket": origin, "account_id": account, "resource_family": family,
             "route_ids": list(routes or ()), "has_route": proof is not None}, routes, proof)


def _snapshot_query(domain, *, pooled, routed=True):
    permit_schema = common._quote(domain.permit_schema)
    projection = (_route_projection(permit_schema, pooled=pooled, batch=True)
                  if routed else "NULL AS route_snapshot")
    return f'''SELECT i.idx, {projection}
        FROM jsonb_to_recordset(%s::jsonb) AS i(
            idx integer, ticket jsonb, account_id bigint, resource_family text,
            route_ids bigint[], has_route boolean)
        JOIN {permit_schema}."operation_execution_permits" p
          ON p.permit_id=i.ticket->>'permit_id'
        JOIN {common._table('operation_runs')} r ON r.id=p.run_id
        JOIN {common._table('operation_tasks')} t ON t.id=r.task_id
        WHERE p.execution_id=i.ticket->>'execution_id' AND p.execution_key=i.ticket->>'execution_key'
          AND p.released_at IS NULL AND p.verification_state='alive'
          AND p.metadata->'settlement_ticket'=i.ticket
          AND r.id=(i.ticket->>'run_id')::bigint AND r.run_uuid=i.ticket->>'run_uuid'
          AND t.id=(i.ticket->>'task_id')::bigint AND t.task_uuid=i.ticket->>'task_uuid'
          AND r.account_id=i.account_id AND r.resource_family=i.resource_family
          AND (r.execution_id=p.execution_id OR (
              r.execution_id IS NULL AND r.status='queued' AND EXISTS (
                  SELECT 1 FROM {common._table('operation_settlement_receipts')} defer
                  WHERE defer.domain_id=i.ticket->>'domain_id' AND defer.ticket_id=i.ticket->>'ticket_id'
                    AND defer.permit_id=p.permit_id AND defer.execution_id=p.execution_id
                    AND defer.task_id=t.id AND defer.run_id=r.id AND defer.run_uuid=r.run_uuid
                    AND defer.transition_kind='defer' AND defer.actual_result->>'status'='queued')))
          AND EXISTS (SELECT 1 FROM {common._table('operation_settlement_domains')}
              WHERE domain_id=i.ticket->>'domain_id' AND operation_schema=i.ticket->>'operation_schema'
                AND permit_schema=i.ticket->>'permit_schema' AND schema_version=%s
                AND capabilities @> %s::jsonb)
          AND (SELECT count(*)=1 AND bool_and(
                   scope_key=i.account_id::text || ':' || i.resource_family AND units=1 AND limit_snapshot=1)
               FROM {permit_schema}."operation_execution_permit_scopes"
               WHERE permit_id=p.permit_id AND scope_kind='account')
          AND ((i.has_route AND r.execution_id=p.execution_id) OR (
              NOT i.has_route
              AND NOT EXISTS (SELECT 1 FROM {common._table('operation_resources')}
                  WHERE run_id=r.id AND NOT {_CONFIRMED_RESOURCE_RELEASE_SQL})
              AND NOT EXISTS (SELECT 1 FROM {common._table('operation_settlement_receipts')} receipt
                  JOIN {common._table('operation_settlement_cleanup')} job ON job.receipt_id=receipt.id
                  WHERE receipt.domain_id=i.ticket->>'domain_id' AND receipt.permit_id=p.permit_id
                    AND receipt.execution_id=p.execution_id AND job.action_kind='resource_release'
                    AND job.state NOT IN ('done','superseded'))))'''


def account_tails_isolated(checks, *, domain, deadline=None, conn=None) -> tuple[bool, ...]:
    """按输入顺序返回已加载判断；一组账号只借用一次期限及一个快照。"""
    from .settlement_reconciliation import _account_tail_cursor

    checks = tuple(checks)
    results = [False] * len(checks)
    prepared = {index: item for index, check in enumerate(checks)
                if (item := _prepare(check, domain, index)) is not None}
    if not prepared:
        return tuple(results)
    _verify_domain_identity(domain)
    pooled = any("proxy_pool_child" in route["payload"]
                 for _, routes, _ in prepared.values() for route in (routes or {}).values())
    with common.settlement_scope(domain, deadline=deadline):
        connection = common._connect() if conn is None else nullcontext(conn)
        with connection as current, _account_tail_cursor(
                current, borrowed=conn is not None, deadline=common.postgres_store._SCOPED_DEADLINE.get()) as cur:
            cur.execute(_snapshot_query(domain, pooled=pooled, routed=any(item[2] is not None for item in prepared.values())),
                        (_json([item[0] for item in prepared.values()]), _RECEIPT_VERSION, _json(_CAPABILITIES)))
            for row in cur.fetchall():
                index, snapshot = ((row["idx"], row["route_snapshot"]) if isinstance(row, Mapping) else row)
                _, routes, proof = prepared[index]
                results[index] = proof is None or _matches_snapshot(snapshot, routes, proof)
    return tuple(results)
