"""真实代理进程验收的合成业务调用和终态提交。"""
from __future__ import annotations
from core.storage.operations import admission_work
from datetime import datetime, timedelta
import os
from types import SimpleNamespace
import uuid
from core.operations.settlement_contracts import seal_intent, thaw
from core.proxy.provider import ProxyLease
from core.storage.operations import permits, settlements, store
from core.storage.proxy import leases as proxy_leases
from core.storage.proxy import pool
from tests.storage_support.operations_proxy_process import proxy_child_lease

def _claim(profile, role):
    task = store.create_runtime_task(
        task_type="plan_check", account_id=None,
        email=f"{role}@proxy-process.example.test",
        resource_family="proxy-process-acceptance", trigger="synthetic_proxy_process",
    )
    run_id = int(task["run"]["id"])
    execution_id = uuid.uuid4().hex
    owner = permits.current_owner()
    if owner["pid"] != os.getpid() or not owner.get("process_start"):
        raise AssertionError("native process start identity is required")
    admitted = admission_work.try_admit(
        execution_key=f"operation_run:{run_id}", task_type="plan_check",
        execution_id=execution_id, run_id=run_id, batch_key="", owner=owner, metadata={},
        policy=lambda conn: ([{"kind": "global", "key": "proxy-process", "limit": 8}], 1, []),
        claim=lambda work, execution: work.claim_operation(
            run_id, execution_id=execution, worker_pid=os.getpid(),
        ),
    )
    if "permit_id" not in admitted or not admitted.get("settlement_ticket"):
        raise AssertionError(f"native admission refused: {admitted.get('blocked_by')}")
    domain = admitted["settlement_domain"]
    origin = thaw(admitted["settlement_ticket"])
    if origin["owner"] != owner or origin["run_uuid"] != admitted["claimed_run"]["run_uuid"]:
        raise AssertionError("repository ticket differs from the claimed original Run")
    child = pool.claim(
        profile, min_ttl=0, max_age=60, allow_reuse=True, reuse_limit=100,
        correlation={"purpose": "plan-check", "operation_task_id": task["id"],
                     "operation_run_id": run_id},
    )
    if child is None or not pool.mark_delivered(child):
        raise AssertionError("real shared proxy child was not delivered")
    execution = SimpleNamespace(
        execution_id=execution_id, permit_id=admitted["permit_id"],
        claimed_run=admitted["claimed_run"], settlement_ticket=admitted["settlement_ticket"],
        settlement_domain=domain,
    )
    context = SimpleNamespace(
        task_id=task["id"], run_id=run_id, run=admitted["claimed_run"],
        execution_id=execution_id, settlement_domain=domain, _execution=execution,
    )
    from core.operations.proxy_resources import capture_proxy_pool_child

    binding = capture_proxy_pool_child(
        SimpleNamespace(lease=child, provider=child.provider, mode="pool"),
        context, actor_scope="owner_process",
    )
    if not binding or binding["execution_id"] != origin["execution_id"]:
        raise AssertionError("new producer did not capture the original execution")
    child_row = proxy_child_lease(child.lease_id)
    if (binding["lease_id"] != child_row["lease_id"]
            or binding["acquired_at"] != child_row["acquired_at"]
            or binding["expires_at"] != child_row["expires_at"]):
        raise AssertionError("descriptor must freeze original child timestamps exactly")
    resource = store.register_resource(
        run_id, resource_type="proxy_lease", provider=child.provider,
        external_id=f"proxy-process:{execution_id}",
        detail={"execution_id": execution_id, "proxy_pool_child": binding},
    )
    identity = {
        "origin": origin, "resource": resource, "binding": binding,
        "owner": owner, "role": role, "profile": profile,
    }
    return identity, child, domain


def _terminal(identity, domain):
    origin = {**identity["origin"], "lease_requirement": "accountless", "leases": []}
    resource = identity["resource"]
    intent = seal_intent(
        kind="terminal", origin=origin,
        payload={"status": "success", "message": "confirmed synthetic process result",
                 "result_summary": {
                     "fixture_business_count": identity["business"]["callback_count"],
                     "fixture_remote_count": identity["business"]["remote_count"],
                 }},
        obligations=({
            "action_kind": "resource_release", "resource_identity": resource["resource_uuid"],
            "blocks_permit": True,
            "payload": {
                "resource_id": resource["id"], "resource_uuid": resource["resource_uuid"],
                "run_id": origin["run_id"], "execution_id": origin["execution_id"],
                "external_id": resource["external_id"], "proxy_pool_child": identity["binding"],
            },
        },),
    )
    receipt = settlements.submit_intent(intent, domain=domain)
    if receipt["actual_result"]["status"] != "success":
        raise AssertionError("original terminal receipt was not committed")
    return receipt


def _seed(profile, seconds):
    slot = pool.reserve_slot(profile, "1024proxy", max_size=8, timeout=30)
    if slot is None:
        raise AssertionError("synthetic pool reserve refused")
    now = datetime.now()
    anchor = ProxyLease(
        uuid.uuid4().hex, "1024proxy", "http://192.0.2.211:8080", "192.0.2.211:8080", now,
        expires_at=now + timedelta(seconds=seconds), exit_ip="198.51.100.211", region="US",
        metadata={"persistent_lease": True},
    )
    proxy_leases.reserve_pending(
        lease_id=anchor.lease_id, provider=anchor.provider, endpoint=anchor.endpoint,
        proxy_url=anchor.proxy_url, acquired_at=now.isoformat(),
        expires_at=anchor.expires_at.isoformat(), purpose="pool-reserve",
    )
    proxy_leases.activate(
        lease_id=anchor.lease_id, exit_ip=anchor.exit_ip, region="US",
        expires_at=anchor.expires_at.isoformat(),
    )
    if not pool.publish(slot, anchor):
        raise AssertionError("synthetic anchor publish refused")
