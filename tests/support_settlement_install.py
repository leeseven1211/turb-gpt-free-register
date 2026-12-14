"""原生结算夹具的依赖保留与 unittest 生命周期安装。"""


def install_native_settlement_fixture(test_case, *, timeout=10.0):
    """Call after native schema init; register cleanup after log/schema patches."""
    from tests.support_settlement import (
        NativeSettlementFixture, NativeSettlementAbort, _RETAINED_NATIVE_FIXTURES,
    )
    fixture = NativeSettlementFixture(timeout=timeout)
    fixture._test_case = test_case
    test_case.settlement_fixture = fixture
    test_class = type(test_case)
    if "_native_settlement_owners" not in test_class.__dict__:
        test_class._native_settlement_owners = []
    test_class._native_settlement_owners.append(test_case)

    def schema_guard():
        for owner in test_class._native_settlement_owners:
            owned_fixture = owner.settlement_fixture
            if not owned_fixture._closed or owned_fixture._blocked_cleanups or id(owner) in _RETAINED_NATIVE_FIXTURES:
                raise NativeSettlementAbort("native settlement remains owned; schema cleanup refused")

    test_class._native_settlement_before_schema_use = staticmethod(schema_guard)

    def after_run(stack, directory):
        if fixture._closed and not fixture._blocked_cleanups:
            return
        # Strong module retention outlives unittest's instance references.
        # Detach only tempfile's automatic finalizer; actual cleanup remains
        # on the retained ExitStack for an explicitly proven later closure.
        directory._finalizer.detach()
        test_case._native_retained_export_scope = (stack, directory)
        _RETAINED_NATIVE_FIXTURES[id(test_case)] = test_case
        raise NativeSettlementAbort("native settlement remains owned; test stage aborted")

    test_case._native_settlement_after_run = after_run
    original_add_cleanup = test_case.addCleanup

    def guarded_cleanup(function, *args, **kwargs):
        def after_settlement():
            try:
                fixture.close()
            except BaseException:
                fixture._blocked_cleanups.append((function, args, kwargs))
                raise
            return function(*args, **kwargs)
        return after_settlement

    # unittest continues through every cleanup after one failure. Guard both
    # already-registered dependencies and later test-body cleanups so none can
    # restore schemas/logs/mocks while an original native actor remains.
    test_case._cleanups[:] = [
        (guarded_cleanup(function, *args, **kwargs), (), {})
        for function, args, kwargs in test_case._cleanups
    ]

    def add_cleanup(function, *args, **kwargs):
        original_add_cleanup(guarded_cleanup(function, *args, **kwargs))

    test_case.addCleanup = add_cleanup
    test_case.addCleanup(fixture.close)
    fixture.start()
    return fixture
