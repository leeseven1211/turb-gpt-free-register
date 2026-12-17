"""核对原执行独占的账号线路。只证明可并行认领，不向清理器授予释放权限。"""
from collections.abc import Mapping

from . import common
from .proxy_resources import _BINDING_FIELDS, _timestamp
from .settlement_identity import _digest, _thaw
from .settlement_resource_cleanup import _CONFIRMED_RESOURCE_RELEASE_SQL


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _valid_child(child, origin, provider):
    if (not isinstance(child, Mapping) or set(child) != _BINDING_FIELDS
            or type(child["version"]) is not int or child["version"] != 1
            or child["actor_scope"] != "owner_process" or child["provider"] != provider
            or any(not _text(child[key]) for key in ("lease_id", "pool_anchor_id", "pool_resource_id"))
            or any(type(child[key]) is not int for key in ("run_id", "task_id"))
            or any(child[key] != origin[key] for key in ("run_id", "task_id", "execution_id", "run_uuid", "domain_id"))):
        return False
    acquired, expires = _timestamp(child["acquired_at"]), _timestamp(child["expires_at"])
    return bool(acquired and expires and acquired.tzinfo == expires.tzinfo and expires > acquired)


def _route_index(proof, origin):
    """校验冻结的显式释放请求；重复资源或子租约不能相互作证。"""
    if (not isinstance(proof, Mapping) or not _text(proof.get("transition_id"))
            or not _text(proof.get("request_digest")) or not isinstance(proof.get("routes"), (tuple, list))):
        return None
    routes, external, leases = {}, set(), set()
    for route in proof["routes"]:
        if not isinstance(route, Mapping) or not _text(route.get("provider")):
            return None
        payload = route.get("payload")
        if (not isinstance(payload, Mapping)
                or type(payload.get("resource_id")) is not int or payload["resource_id"] <= 0
                or not _text(payload.get("resource_uuid")) or not _text(payload.get("external_id"))
                or type(payload.get("run_id")) is not int or payload["run_id"] != origin["run_id"]
                or payload.get("execution_id") != origin["execution_id"]
                or payload["resource_id"] in routes or payload["external_id"] in external):
            return None
        if "proxy_pool_child" in payload:
            child = payload["proxy_pool_child"]
            if not _valid_child(child, origin, route["provider"]) or child["lease_id"] in leases:
                return None
            leases.add(child["lease_id"])
        external.add(payload["external_id"])
        routes[payload["resource_id"]] = _thaw(route)
    return routes


def _route_projection(permit_schema, *, pooled, batch=False):
    """单次快照只取核对字段。普通线路不依赖代理池表。"""
    route_ids = "i.route_ids" if batch else "%s::bigint[]"
    ticket_id = "i.ticket->>'ticket_id'" if batch else "%s"
    domain_id = "i.ticket->>'domain_id'" if batch else "%s"
    child = "NULL"
    if pooled:
        child = f"""(SELECT jsonb_build_object(
            'provider', l.provider, 'acquired_at', l.acquired_at, 'expires_at', l.expires_at,
            'pool_resource_id', l.data->>'pool_resource_id', 'pool_anchor_id', l.data->>'pool_anchor_id',
            'state', l.state)
            FROM {permit_schema}."proxy_leases" l
            WHERE l.lease_id=x.detail->'proxy_pool_child'->>'lease_id'
              AND l.operation_task_id=t.id AND l.operation_run_id=r.id
              AND (l.account_id IS NULL OR l.account_id=r.account_id)
              AND l.data->>'delivery_state'='delivered')"""
    return f"""jsonb_build_object(
        'status', r.status,
        'resources', (SELECT jsonb_agg(jsonb_build_object(
            'id', x.id, 'resource_uuid', x.resource_uuid, 'external_id', x.external_id,
            'type', x.resource_type, 'provider', x.provider, 'state', x.state,
            'execution_id', x.detail->>'execution_id', 'actor_scope', x.detail->>'actor_scope',
            'terminal_status', x.detail->>'terminal_run_status',
            'proxy_pool_child', x.detail->'proxy_pool_child', 'lease', {child}))
            FROM {common._table('operation_resources')} x
            WHERE x.run_id=r.id AND (x.id=ANY({route_ids}) OR NOT {_CONFIRMED_RESOURCE_RELEASE_SQL})),
        'receipt', (SELECT jsonb_build_object(
            'transition_id', s.transition_id, 'request_digest', s.request_digest,
            'original', s.transition_kind='terminal' AND s.run_id=r.id AND s.run_uuid=r.run_uuid
                AND s.ticket_id={ticket_id} AND s.task_id=t.id AND s.actual_result->>'status'=r.status,
            'jobs', (SELECT jsonb_agg(jsonb_build_object(
                'action', j.action_kind, 'identity', j.resource_identity, 'state', j.state,
                'payload', CASE WHEN j.action_kind='resource_release' THEN j.payload END,
                'valid', j.domain_id=s.domain_id AND j.run_id=s.run_id AND j.run_uuid=s.run_uuid
                    AND j.execution_id=s.execution_id AND j.permit_id=s.permit_id
                    AND j.last_error_code IS NULL AND j.blocks_permit
                    AND ((j.state='pending' AND j.attempts=0 AND j.completed_at IS NULL
                          AND j.claim_token IS NULL AND j.claim_until IS NULL)
                      OR (j.state='claimed' AND j.attempts=1 AND j.completed_at IS NULL
                          AND j.claim_token<>'' AND j.claim_until>clock_timestamp())
                      OR (j.state IN ('done','superseded') AND j.attempts=1 AND j.completed_at IS NOT NULL
                          AND j.claim_token IS NULL AND j.claim_until IS NULL))))
                FROM {common._table('operation_settlement_cleanup')} j
                WHERE j.receipt_id=s.id AND (j.action_kind='resource_release' OR j.blocks_permit)))
            FROM {common._table('operation_settlement_receipts')} s
            WHERE s.domain_id={domain_id} AND s.permit_id=p.permit_id AND s.execution_id=p.execution_id)
        ) AS route_snapshot"""


def _child_matches(resource, child):
    if _digest(resource["proxy_pool_child"]) != _digest(child):
        return False
    if child is None:
        return True
    lease = resource["lease"]
    if not lease or any(lease[key] != child[key] for key in ("provider", "pool_resource_id", "pool_anchor_id")):
        return False
    # 账本固定写入六位微秒，冻结时 isoformat 可能省略全零尾数。
    if any(_timestamp(lease[key]) != _timestamp(child[key]) for key in ("acquired_at", "expires_at")):
        return False
    return lease["state"] in {"released", "recent"} or (
        lease["state"] in {"pool_leased", "shared_leased"} and resource["state"] != "released"
    )


def _matches_state(resource, snapshot):
    if resource["state"] == "released":
        return True
    if snapshot["receipt"] is None:
        return resource["state"] == "acquired"
    # 正常终态事务将尚未归还的资源标为待核对，清理作业仍须是首次 pending。
    return resource["state"] == "reconciliation_required" and resource["terminal_status"] == snapshot["status"]


def _matches_snapshot(snapshot, routes, proof):
    resources = snapshot["resources"] or []
    if {resource["id"] for resource in resources} != routes.keys():
        return False
    expected = {}
    for resource in resources:
        route = routes[resource["id"]]
        payload = route["payload"]
        if (resource["type"] != "proxy_lease" or not _matches_state(resource, snapshot)
                or resource["provider"] != route["provider"] or resource["actor_scope"] != "owner_process"
                or any(resource[key] != payload[key] for key in ("resource_uuid", "external_id", "execution_id"))
                or not _child_matches(resource, payload.get("proxy_pool_child"))):
            return False
        expected[f"operation-resource:{resource['resource_uuid']}"] = (payload, resource["state"])
    receipt = snapshot["receipt"]
    if receipt is None:
        return snapshot["status"] == "running"
    if (not receipt["original"] or snapshot["status"] not in common._TERMINAL_STATUSES
            or any(receipt[key] != proof[key] for key in ("transition_id", "request_digest"))):
        return False
    for job in receipt["jobs"] or ():
        if not job["valid"]:
            return False
        if job["action"] in {"dependency_ready", "run_log"}:
            continue
        if job["action"] != "resource_release" or job["identity"] not in expected:
            return False
        payload, state = expected.pop(job["identity"])
        if _digest(job["payload"]) != _digest(payload) or job["state"] not in {"pending", "claimed", "done"}:
            return False
        if job["state"] != "pending" and state != "released":
            return False
    return not expected
