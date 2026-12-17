"""首次终态回执只确认已经归还的精确资源义务，不执行资源动作。"""
from collections import Counter
from collections.abc import Mapping

from sqlalchemy import select

from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_runtime_entities import OperationResource as Resource

from . import common
from ._settlement_route_scope import _valid_child
from .settlement_resource_cleanup import _resource_release_confirmed, _resource_release_identity
from .settlement_identity import _digest, _protocol


_REQUIRED = {"resource_id", "resource_uuid", "external_id", "run_id", "execution_id"}


def _resource_candidates(obligations, origin):
    """只校验完整原输入；重复或歧义不能借用后续义务的资源证明。"""
    releases = [item for item in obligations if item[0] == "resource_release"]
    if not releases:
        return (), ()
    keys = Counter((item[0], item[1]) for item in releases)
    ids = []
    for _, identity, payload, blocking in releases:
        if (keys[("resource_release", identity)] != 1 or blocking is not True
                or not isinstance(payload, Mapping) or not _REQUIRED.issubset(payload)
                or set(payload) - (_REQUIRED | {"proxy_pool_child"})
                or type(payload["resource_id"]) is not int or not 0 < payload["resource_id"] < 2**63
                or type(payload["run_id"]) is not int or payload["run_id"] != origin["run_id"]
                or any(not isinstance(payload[key], str) or not payload[key]
                       for key in ("resource_uuid", "external_id", "execution_id"))
                or payload["execution_id"] != origin["execution_id"]
                or identity != f"operation-resource:{payload['resource_uuid']}"):
            return (), ()
        child = payload.get('proxy_pool_child')
        if 'proxy_pool_child' in payload and (
                not isinstance(child, Mapping) or type(child.get('run_id')) is not int
                or type(child.get('task_id')) is not int
                or any(type(child.get(key)) is not type(origin.get(key)) or child.get(key) != origin.get(key)
                       for key in ('domain_id', 'task_id', 'run_id', 'run_uuid', 'execution_id'))):
            return (), ()
        ids.append(payload["resource_id"])
    if len(set(ids)) != len(ids):
        return (), ()
    return releases, ids


def _confirmed_resource_rows(releases, origin, rows):
    """仅消费调用方在原事务内已锁定的资源事实，不另取连接或查询。"""
    resources = {row["id"]: row for row in rows}
    for _, _, payload, _ in releases:
        resource = resources.get(payload["resource_id"])
        if (resource is None or resource.get('run_id') != origin['run_id']
                or resource["resource_uuid"] != payload["resource_uuid"]
                or resource["external_id"] != payload["external_id"]
                or not _resource_release_confirmed(resource)):
            return frozenset()
        if 'proxy_pool_child' in payload and not _valid_child(
                payload['proxy_pool_child'], origin, resource['provider']):
            return frozenset()
        detail = common._decode(resource.get('detail')) or {}
        if not isinstance(detail, Mapping):
            return frozenset()
        try:
            _resource_release_identity(resource, payload)
        except (ValueError, _protocol().OperationSettlementConflict):
            return frozenset()
        if _digest(detail.get('proxy_pool_child')) != _digest(payload.get('proxy_pool_child')):
            return frozenset()
    return frozenset(identity for _, identity, _, _ in releases)


def _confirmed_resource_jobs(obligations, origin, rows):
    releases, _ = _resource_candidates(obligations, origin)
    return _confirmed_resource_rows(releases, origin, rows)


def confirmed_resource_jobs(connection, obligations, origin):
    """先取全部精确资源锁；有重复、歧义或未确认项时全组保留 pending。"""
    releases, ids = _resource_candidates(obligations, origin)
    if not releases:
        return frozenset()
    rows = entities.rows(connection, select(*entities.columns(Resource)).where(
        Resource.run_id == int(origin["run_id"]), Resource.id.in_(sorted(ids)),
    ).order_by(Resource.id).with_for_update())
    return _confirmed_resource_rows(releases, origin, rows)
