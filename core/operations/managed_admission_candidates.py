"""普通全新受管候选的扩组前筛；只作优化提示，存储仍锁后复验。"""
from collections.abc import Mapping


def _positive(value):
    return type(value) is int and value > 0


def _wide_run(run):
    data = run.get("data")
    if not isinstance(data, Mapping):
        return None
    identifiers = (run.get("account_id"), data.get("bulk_target_round_id"), run.get("task_id"), run.get("id"))
    batch, kind, family = run.get("batch_id"), run.get("task_type"), run.get("resource_family")
    if (run.get("status") != "queued" or run.get("started_at") is not None
            or not _positive(batch) or not all(_positive(value) for value in identifiers)
            or not isinstance(kind, str) or not kind or not isinstance(family, str) or not family
            or (data.get("registration_completion") and family == "registration_completion")):
        return None
    return (batch, kind, family), identifiers


def _wide_group(runs, arguments):
    if len(runs) != len(arguments):
        return False
    key, seen = None, [set() for _ in range(4)]
    for run, argument in zip(runs, arguments):
        candidate = _wide_run(run)
        if candidate is None:
            return False
        current, identifiers = candidate
        if key is not None and current != key:
            return False
        if any(identity in present for identity, present in zip(identifiers, seen)):
            return False
        scopes = argument.get("extra_scopes", ())
        if (len(scopes) != 1 or scopes[0].get("kind") != "account"
                or scopes[0].get("key") != f"{identifiers[0]}:{current[2]}"
                or scopes[0].get("limit") != 1 or scopes[0].get("units", 1) != 1):
            return False
        for identity, present in zip(identifiers, seen):
            present.add(identity)
        key = current
    return key is not None
