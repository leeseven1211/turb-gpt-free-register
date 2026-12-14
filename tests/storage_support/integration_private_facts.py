"""固定领域的历史测试准备与观测，保留各原模块的动态替换。"""

from tests.storage_support.isolation import require_isolated


def admin_repository_PageRequest(*args, **kwargs):
    from core.storage import admin_repository

    return admin_repository.PageRequest(*args, **kwargs)


def admin_repository_codex_item(*args, **kwargs):
    from core.storage import admin_repository

    return admin_repository._codex_item(*args, **kwargs)


def operations_bulk_freeze_selection(*args, **kwargs):
    require_isolated()
    from core.storage.operations import bulk

    return bulk.freeze_selection(*args, **kwargs)


def operations_common_now(*args, **kwargs):
    require_isolated()
    from core.storage.operations import common

    return common._now(*args, **kwargs)


def operations_runtime_create_runtime_task(*args, **kwargs):
    require_isolated()
    from core.storage.operations import runtime

    return runtime.create_runtime_task(*args, **kwargs)


def operations_store_append_runtime_event(*args, **kwargs):
    require_isolated()
    from core.storage.operations import store

    return store.append_runtime_event(*args, **kwargs)


def operations_store_claim_run(*args, **kwargs):
    require_isolated()
    from core.storage.operations import store

    return store.claim_run(*args, **kwargs)


def operations_store_create_runtime_task(*args, **kwargs):
    require_isolated()
    from core.storage.operations import store

    return store.create_runtime_task(*args, **kwargs)


def operations_store_get_run(*args, **kwargs):
    require_isolated()
    from core.storage.operations import store

    return store.get_run(*args, **kwargs)


def operations_store_get_task(*args, **kwargs):
    require_isolated()
    from core.storage.operations import store

    return store.get_task(*args, **kwargs)


def operations_store_request_run_cancel(*args, **kwargs):
    require_isolated()
    from core.storage.operations import store

    return store.request_run_cancel(*args, **kwargs)


def sub2api_association_policy(*args, **kwargs):
    require_isolated()
    from core.storage import sub2api

    return sub2api.association_policy(*args, **kwargs)


def sub2api_disconnect_target(*args, **kwargs):
    require_isolated()
    from core.storage import sub2api

    return sub2api.disconnect_target(*args, **kwargs)


def sub2api_enqueue_due(*args, **kwargs):
    require_isolated()
    from core.storage import sub2api

    return sub2api.enqueue_due(*args, **kwargs)


def sub2api_list_association_targets(*args, **kwargs):
    require_isolated()
    from core.storage import sub2api

    return sub2api.list_association_targets(*args, **kwargs)


def records_now(*args, **kwargs):
    require_isolated()
    from core.storage import records

    return records._now(*args, **kwargs)
