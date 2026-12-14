"""真实代理进程验收的生产者、被动恢复者和子进程入口。"""
from __future__ import annotations
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
import time
from unittest.mock import patch
from core.storage.operations import permits, settlements, store
from core.storage.proxy import pool
from tests.operations.proxy_process_protocol import _read, _write, _wait_file, _sources
from tests.storage_support.operations_proxy_process import initialize_process_schema as _initialize, original_permit as _permit, original_resource as _resource, original_business as _business, original_cleanup_jobs as _jobs
from tests.operations.proxy_process_business import _claim, _terminal, _seed

def _producer(request, directory):
    role = request["role"]
    profile = request["profile"]
    if role == "original":
        _seed(profile, 12 if request["window"] == "child_expires" else 120)
    identity, child, domain = _claim(profile, role)
    counter_path = directory / "business.json"
    counters = _read(counter_path) if counter_path.exists() else {"callback_count": 0, "remote_count": 0}
    counters["callback_count"] += 1  # One actual synthetic business invocation.
    _write(counter_path, counters)
    identity["business"] = counters
    if role == "original":
        identity["receipt"] = _terminal(identity, domain)
        if request["window"] in {"child_released", "resource_confirmed"}:
            pool.release(child, reason="original_business_finished")
        if request["window"] == "resource_confirmed":
            if not store.release_resource(identity["resource"]["id"]):
                raise AssertionError("original resource confirmation did not commit")
        identity["window"] = request["window"]
    identity["source"] = _sources()
    _write(directory / "gate.json", identity)
    _wait_file(directory / "finish.json", timeout=60)
    if role != "successor":
        raise AssertionError("original crash producer must be killed at its gate")
    pool.release(child, reason="successor_normal_finish")
    if not store.release_resource(identity["resource"]["id"]):
        raise AssertionError("successor resource confirmation failed")
    receipt = _terminal(identity, domain)
    _write(directory / "normal-finish.json", {
        "receipt": receipt, "owner": identity["owner"], "source": _sources(),
    })


def _drain(identity, *, directory):
    domain = permits._settlement_domain()
    origin = identity["origin"]
    if (domain.domain_id != origin["domain_id"]
            or permits.owner_liveness(origin["owner"]) != "exited"):
        raise AssertionError("cleanup requires the exact actually exited original process")
    attempts = []
    observations = []
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        result = settlements.run_cleanup_once(
            domain=domain, permit_id=origin["permit_id"], execution_id=origin["execution_id"],
        )
        if result is not None:
            attempts.append(result)
            if result["state"] not in {"pending", "done", "superseded"}:
                raise AssertionError(f"unexpected cleanup outcome: {result}")
        blocked = settlements.cleanup_blocks_permit(
            origin["permit_id"], origin["execution_id"], domain=domain,
        )
        observed_at = datetime.now()
        resource = _resource(identity)
        observations.append({
            "observed_at": observed_at.isoformat(), "cleanup": result,
            "resource_state": resource["state"], "permit_blocked": blocked,
        })
        if (identity.get("window") == "child_expires"
                and resource["state"] == "released"
                and observed_at < datetime.fromisoformat(identity["binding"]["expires_at"])):
            raise AssertionError("passive reconciliation confirmed an unreturned unexpired child")
        if not blocked:
            if not permits.release(
                origin["permit_id"], origin["execution_id"],
                schema=domain.permit_schema, database_url=domain.database_url,
            ):
                raise AssertionError("native permit gate refused the completed original")
            _write(directory / "cleanup-attempts.json", attempts)
            _write(directory / "cleanup-observations.json", observations)
            return
        if _permit(origin)["released_at"] is not None:
            raise AssertionError("native permit released while cleanup still blocks")
        if permits.release(
            origin["permit_id"], origin["execution_id"],
            schema=domain.permit_schema, database_url=domain.database_url,
        ):
            raise AssertionError("permit gate bypassed outstanding cleanup")
        time.sleep(.05)
    _write(directory / "cleanup-attempts.json", attempts)
    _write(directory / "cleanup-observations.json", observations)
    raise AssertionError("original cleanup did not converge within the synthetic fixture window")


def _replacement(request, directory):
    identity = request["original"]
    forbidden_calls = []

    def forbidden(*args, **kwargs):
        forbidden_calls.append("provider_or_pool_release")
        raise AssertionError("passive reconciliation must not release or call a provider")

    _write(directory / "started.json", {"owner": permits.current_owner()})
    _wait_file(directory / "go.json")
    with ExitStack() as stack:
        for target in (
            "requests.sessions.Session.request", "core.proxy.provider.release_proxy",
            "core.proxy.pool.release", "core.storage.proxy.pool.release",
            "core.storage.proxy.leases.release",
        ):
            stack.enter_context(patch(target, side_effect=forbidden))
        _drain(identity, directory=directory)
    if forbidden_calls:
        raise AssertionError("replacement attempted a forbidden active release")
    _write(directory / "result.json", {
        "owner": permits.current_owner(), "resource": _resource(identity),
        "permit": _permit(identity["origin"]), "business": _business(identity),
        "jobs": _jobs(identity), "forbidden_calls": forbidden_calls, "source": _sources(),
    })


def _child_main(request_path, directory):
    request = _read(request_path)
    directory = Path(directory)
    _initialize()
    with patch("requests.sessions.Session.request",
               side_effect=AssertionError("process fixture cannot access a remote service")):
        if request["role"] == "replacement":
            _replacement(request, directory)
        else:
            _producer(request, directory)
