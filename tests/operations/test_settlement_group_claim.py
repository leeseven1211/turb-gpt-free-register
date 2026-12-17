"""整组提交前重新证明尾项；中间步骤不能沿用旧数据库证明。"""
from contextlib import nullcontext
from functools import partial
from threading import RLock
from time import monotonic
from types import SimpleNamespace

import pytest

from core.operations import settlement_admission, settlement_claim


def environment():
    tail = SimpleNamespace
    class Tail:
        def __init__(self, account):
            self._account_scope = (account, "openai_interactive")
            self._resource_generation = 0
            self.released = False
    tails = [Tail(101)]
    owner = tail(_LOCK=RLock(), time=tail(monotonic=monotonic))
    owner._claim_healthy = lambda: True
    owner._pending_tails = lambda: [item for item in tails if not item.released]
    owner._scope_is_proven = lambda item: item._account_scope is not None
    owner._candidate_scope = settlement_admission._candidate_scope
    owner._candidate_fits = partial(settlement_admission._candidate_fits, owner)
    owner._update_admission = lambda: None
    owner._operation_deadline = lambda deadline=None: nullcontext(deadline or monotonic() + 5)
    owner.classify_failure = lambda error: ("timeout", True)
    return owner, tails, Tail


def candidate(account):
    return {"index": account, "execution_key": f"operation_run:{account}",
            "scopes": [{"kind": "account", "key": f"{account}:openai_interactive", "limit": 1}],
            "claimed": {"id": account, "account_id": account, "resource_family": "openai_interactive"}}


def verify(owner, candidates, phase):
    return settlement_claim.claim_group_allowed(owner, candidates, phase=phase, conn=None)


def test_stable_group_proves_tails_twice_and_memory_steps_never_read_storage():
    owner, tails, _ = environment()
    observed = []
    owner._scope_in_storage = lambda item, scope, **kwargs: observed.append(scope[0]) or True
    members = tuple(candidate(account) for account in range(201, 209))
    assert verify(owner, members, "pre")
    for member in members:
        assert verify(owner, (member,), "memory")
        assert verify(owner, (member,), "memory")
    assert verify(owner, members, "final")
    assert observed == [101, 101]


def test_final_proof_rechecks_external_change_without_local_generation_change():
    owner, tails, _ = environment()
    valid = [True]
    owner._scope_in_storage = lambda *args, **kwargs: valid[0]
    members = (candidate(201), candidate(202))
    assert verify(owner, members, "pre")
    assert verify(owner, members, "memory")
    valid[0] = False
    assert not verify(owner, members, "final")
    assert tails[0]._account_scope is None


def test_preproof_does_not_drop_unrelated_candidate_when_one_account_conflicts():
    owner, _, _ = environment()
    owner._scope_in_storage = lambda *args, **kwargs: True
    members = (candidate(101), candidate(202))
    assert verify(owner, members, "pre")
    assert not verify(owner, members[:1], "memory")
    assert verify(owner, members[1:], "memory")
    assert verify(owner, members[1:], "final")


@pytest.mark.parametrize("scopes", [[], [
    {"kind": "account", "key": "201:registration_completion", "limit": 1},
    {"kind": "account", "key": "201:openai_interactive", "limit": 1},
]])
def test_without_tails_preserves_accountless_and_dual_account_scope_candidates(scopes):
    owner, tails, _ = environment()
    tails.clear()
    member = {**candidate(201), "scopes": scopes}
    assert verify(owner, (member,), "memory")
    assert verify(owner, (member,), "final")


def test_final_proof_includes_tail_arriving_during_its_database_check():
    owner, tails, Tail = environment()
    calls = []
    def read(item, scope, **kwargs):
        calls.append(scope[0])
        if len(calls) == 1:
            tails.append(Tail(202))
        return True
    owner._scope_in_storage = read
    assert not verify(owner, (candidate(201), candidate(202)), "final")
    assert calls == [101]


def test_final_proof_checks_new_unrelated_tail_before_approving(monkeypatch):
    owner, tails, Tail = environment()
    batches = []
    def read(_owner, checks, **kwargs):
        batches.append([scope[0] for scope, generation in checks.values()])
        if len(batches) == 1:
            tails.append(Tail(103))
        return {item: True for item in checks}
    tails.append(Tail(102))
    monkeypatch.setattr(settlement_claim, "_batch_in_storage", read)
    owner._scope_in_storage = lambda item, scope, **kwargs: batches.append([scope[0]]) or True
    assert verify(owner, (candidate(201), candidate(202)), "final")
    assert batches == [[101, 102], [103]]


def test_final_rechecks_scope_generation_changed_while_reading():
    owner, _, _ = environment()
    calls = []
    def read(item, scope, **kwargs):
        calls.append(scope[0])
        if len(calls) == 1:
            item._resource_generation += 1
        return True
    owner._scope_in_storage = read
    assert verify(owner, (candidate(201),), "final")
    assert calls == [101, 101]


@pytest.mark.parametrize("phase", ["pre", "memory", "final"])
def test_group_deadline_is_enforced_even_without_tails(phase):
    owner, tails, _ = environment()
    tails.clear()
    owner._operation_deadline = lambda deadline=None: nullcontext(monotonic() - 1)
    with pytest.raises(TimeoutError):
        verify(owner, (candidate(201),), phase)


@pytest.mark.parametrize("phase", ["memory", "final"])
def test_unhealthy_owner_or_claimed_identity_mismatch_cannot_pass(phase):
    owner, _, _ = environment()
    owner._scope_in_storage = lambda *args, **kwargs: True
    invalid = candidate(201)
    invalid["claimed"]["account_id"] = 999
    assert not verify(owner, (candidate(201), invalid), phase)
    owner._claim_healthy = lambda: False
    assert not verify(owner, (candidate(201),), phase)
