"""准入期间只增量核验变化账号，保持无关账号的持续补位。"""
from functools import partial
from contextlib import nullcontext
from threading import RLock
from time import monotonic
from types import SimpleNamespace

import pytest

from core.operations import settlement_admission


class Tail:
    def __init__(self, account):
        self._account_scope = (account, "openai_interactive")
        self._resource_generation = 0
        self.released = False


def make_owner():
    tails = [Tail(101)]
    owner = SimpleNamespace(_LOCK=RLock())
    owner._claim_healthy = lambda: True
    owner._pending_tails = lambda: [item for item in tails if not item.released]
    owner._candidate_scope = settlement_admission._candidate_scope
    owner._scope_is_proven = lambda item: item._account_scope is not None
    owner._candidate_fits = partial(settlement_admission._candidate_fits, owner)
    owner._update_admission = lambda: None
    owner._operation_deadline = lambda deadline=None: nullcontext(deadline or monotonic() + 5)
    owner.time = SimpleNamespace(monotonic=monotonic)
    owner.classify_failure = lambda error: ("timeout", True)
    return owner, tails


def claim(owner):
    return settlement_admission.claim_allowed(
        owner, "operation_run:303",
        [{"kind": "account", "key": "303:openai_interactive", "limit": 1}], conn=None,
    )


@pytest.mark.parametrize("arrivals", [0, 1, 12])
def test_unrelated_tails_arriving_during_check_are_verified_incrementally(arrivals):
    owner, tails = make_owner()
    observed = []

    def verify(item, scope, *, conn, deadline):
        observed.append(scope[0])
        if len(observed) <= arrivals:
            tails.append(Tail(200 + len(observed)))
        return True

    owner._scope_in_storage = verify
    assert claim(owner)
    assert observed == [101] + list(range(201, 201 + arrivals))


@pytest.mark.parametrize("change", ["same_account", "unproven", "unhealthy", "changed_generation"])
def test_new_conflict_or_lost_evidence_still_prevents_claim(change):
    owner, tails = make_owner()

    def verify(item, scope, *, conn, deadline):
        if change == "same_account":
            tails.append(Tail(303))
        elif change == "unproven":
            added = Tail(202)
            added._account_scope = None
            tails.append(added)
        elif change == "unhealthy":
            owner._claim_healthy = lambda: False
        else:
            item._resource_generation += 1
            item._account_scope = None
        return True

    owner._scope_in_storage = verify
    assert not claim(owner)


def test_failed_tail_verification_closes_claim():
    owner, tails = make_owner()
    owner._scope_in_storage = lambda *args, **kwargs: False
    assert not claim(owner)
    assert tails[0]._account_scope is None



def test_two_batches_only_query_new_items(monkeypatch):
    from core.operations import settlement_claim
    owner, tails = make_owner()
    tails.append(Tail(102))
    batches = []

    def batch(_owner, checks, *, conn, deadline):
        accounts = [scope[0] for scope, generation in checks.values()]
        batches.append(accounts)
        if len(batches) == 1:
            tails.extend([Tail(201), Tail(202)])
        return {item: True for item in checks}

    monkeypatch.setattr(settlement_claim, "_batch_in_storage", batch)
    assert claim(owner)
    assert batches == [[101, 102], [201, 202]]


def test_changed_generation_with_same_scope_is_checked_again(monkeypatch):
    from core.operations import settlement_claim
    owner, tails = make_owner()
    tails.append(Tail(102))
    batches, singles = [], []

    def batch(_owner, checks, *, conn, deadline):
        batches.append([scope[0] for scope, generation in checks.values()])
        if len(batches) == 1:
            tails.extend([Tail(201), Tail(202)])
        else:
            tails[0]._resource_generation += 1
        return {item: True for item in checks}

    owner._scope_in_storage = lambda item, scope, **kwargs: singles.append(scope[0]) or True
    monkeypatch.setattr(settlement_claim, "_batch_in_storage", batch)
    assert claim(owner)
    assert batches == [[101, 102], [201, 202]]
    assert singles == [101]


def test_separate_claims_recheck_the_same_tail():
    owner, tails = make_owner()
    calls = []
    owner._scope_in_storage = lambda item, scope, **kwargs: calls.append(scope[0]) or True
    assert claim(owner)
    assert claim(owner)
    assert calls == [101, 101]


def test_incremental_rounds_share_total_deadline():
    owner, tails = make_owner()
    now = [0.0]
    owner.time = SimpleNamespace(monotonic=lambda: now[0])
    owner._operation_deadline = lambda deadline=None: nullcontext(2.0)
    deadlines = []

    def verify(item, scope, *, conn, deadline):
        deadlines.append(deadline)
        tails.append(Tail(200 + len(deadlines)))
        now[0] += 1.1
        return True

    owner._scope_in_storage = verify
    with pytest.raises(TimeoutError):
        claim(owner)
    assert deadlines == [2.0, 2.0]
    assert all(item._scope_error == "timeout" for item in tails)


@pytest.mark.parametrize("failure", ["short_result", "exception", "expired"])
def test_batch_failure_never_opens_admission(monkeypatch, failure):
    from core.operations import settlement_claim
    from core.storage.operations import admission_work
    owner, tails = make_owner()
    tails.append(Tail(102))
    domain = object()
    for item in tails:
        item.execution = SimpleNamespace(settlement_domain=domain)
        item.ticket = {}

    def failed(*args, **kwargs):
        if failure == "exception":
            raise RuntimeError("模拟核验失败")
        if failure == "expired":
            owner.time = SimpleNamespace(monotonic=lambda: float("inf"))
            return (True, True)
        return (True,)

    monkeypatch.setattr(admission_work, "account_tails_isolated", failed)
    with pytest.raises((ValueError, RuntimeError, TimeoutError)):
        claim(owner)
    assert all(item._scope_error == "timeout" for item in tails)
