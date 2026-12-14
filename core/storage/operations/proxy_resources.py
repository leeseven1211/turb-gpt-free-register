"""Passive exact proxy-child evidence for an original operation resource.

This adapter only reads an existing child and acknowledges local borrowing
responsibility. It never returns a proxy, changes inventory, or proves a remote
business outcome.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime

from core.storage.operations import common as _common
from sqlalchemy import bindparam, func, select, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.operation_runtime_entities import OperationResource
from core.storage.orm.operation_commands import first
from core.storage.orm.record_entities import record_model


_BINDING_FIELDS = frozenset({
    "version", "domain_id", "task_id", "run_id", "run_uuid", "execution_id",
    "provider", "lease_id", "pool_resource_id", "pool_anchor_id",
    "acquired_at", "expires_at", "actor_scope",
})


def _timestamp(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError, OverflowError):
        return None


def _positive_id(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def reconcile_proxy_resource(cur, *, resource, binding, origin, domain) -> bool:
    """CAS one exact resource after its process and child responsibility ended.

    The caller holds the original permit/Run/resource locks and validates its
    receipt claim or independent disposition. No caller-supplied stop boolean
    replaces the original process identity.
    """
    if not isinstance(resource, Mapping) or not isinstance(binding, Mapping) or not isinstance(origin, Mapping):
        return False
    detail = _common._decode(resource.get("detail")) or {}
    if (not isinstance(detail, Mapping) or set(binding) != _BINDING_FIELDS
            or binding.get("version") != 1 or isinstance(binding.get("version"), bool)
            or binding.get("actor_scope") != "owner_process"
            or detail.get("proxy_pool_child") != dict(binding)
            or resource.get("state") not in {"acquired", "reconciliation_required"}
            or resource.get("resource_type") != "proxy_lease"
            or not _positive_id(binding.get("task_id")) or not _positive_id(binding.get("run_id"))):
        return False
    if (str(binding.get("domain_id") or "") != str(domain.domain_id)
            or str(origin.get("domain_id") or "") != str(domain.domain_id)
            or int(resource.get("run_id") or 0) != binding["run_id"]
            or int(origin.get("run_id") or 0) != binding["run_id"]
            or int(origin.get("task_id") or 0) != binding["task_id"]):
        return False
    for key in ("run_uuid", "execution_id"):
        if not binding.get(key) or str(binding[key]) != str(origin.get(key) or ""):
            return False
    if (str(detail.get("execution_id") or "") != str(binding["execution_id"])
            or not binding.get("provider")
            or str(resource.get("provider") or "") != str(binding["provider"])
            or any(not isinstance(binding.get(key), str) or not binding[key]
                   for key in ("lease_id", "pool_resource_id", "pool_anchor_id"))):
        return False
    acquired = _timestamp(binding.get("acquired_at"))
    expiry = _timestamp(binding.get("expires_at"))
    if acquired is None or expiry is None or acquired.tzinfo != expiry.tzinfo:
        return False
    if expiry <= acquired:
        return False
    from core.storage.operations.recovery import _original_process_exited
    owner = origin.get("owner")
    if not isinstance(owner, Mapping) or not _original_process_exited(owner):
        return False
    from core.storage import records
    from core.storage.orm.session import orm_session
    _common._quote(domain.permit_schema)
    lease = record_model(records.PROXY_LEASES)
    with orm_session(cur.connection) as session:
        session.bind.execution_options(schema_translate_map={"turb": domain.permit_schema})
        child = session.execute(select(lease.lease_id, lease.provider, lease.state, lease.acquired_at, lease.expires_at,
            lease.operation_task_id, lease.operation_run_id, lease.data).where(lease.lease_id == binding["lease_id"]
            ).with_for_update(read=True)).mappings().first()
    if not child:
        return False
    child_data = _common._decode(child.get("data")) or {}
    if not isinstance(child_data, Mapping):
        return False
    if (str(child.get("lease_id") or "") != binding["lease_id"]
            or str(child.get("provider") or "") != str(binding["provider"])
            or str(child_data.get("pool_resource_id") or "") != binding["pool_resource_id"]
            or str(child_data.get("pool_anchor_id") or "") != binding["pool_anchor_id"]
            or child.get("operation_task_id") != binding["task_id"]
            or child.get("operation_run_id") != binding["run_id"]
            or _timestamp(child.get("acquired_at")) != acquired
            or _timestamp(child.get("expires_at")) != expiry):
        return False
    if child.get("state") in {"released", "recent"}:
        evidence = "exact_child_released"
    elif (child.get("state") in {"pool_leased", "shared_leased"}
          and datetime.now(expiry.tzinfo) >= expiry):
        evidence = "exact_child_expired"
    else:
        return False
    statement = update(OperationResource).values(
        state="released", released_at=func.now(),
        detail=OperationResource.detail.op("||")({"proxy_child_release_evidence": evidence}),
    ).where(OperationResource.id == int(resource["id"]), OperationResource.run_id == binding["run_id"],
        OperationResource.resource_uuid == str(resource["resource_uuid"]), OperationResource.external_id == str(resource.get("external_id") or ""),
        OperationResource.resource_type == "proxy_lease", OperationResource.provider == str(binding["provider"]),
        OperationResource.state.in_(("acquired", "reconciliation_required")),
        OperationResource.detail["execution_id"].astext == str(binding["execution_id"]),
        OperationResource.detail["proxy_pool_child"] == bindparam("proxy_binding", _common._decode(_common._json(dict(binding))), type_=JSONB)).returning(OperationResource.id)
    return first(cur.connection, statement) is not None
