"""结算仓储的兼容入口。读回执时不启动迁移，不重放业务写入。"""
from __future__ import annotations

from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import (
    _RECEIPT_VERSION as _RECEIPT_VERSION,
    _CAPABILITIES as _CAPABILITIES,
    _CLEANUP_KINDS as _CLEANUP_KINDS,
    _protocol as _protocol,
    _thaw as _thaw,
    _digest as _digest,
    _json as _json,
    _verify_domain_identity as _verify_domain_identity,
    _identity as _identity,
    initialize_schema as initialize_schema,
    _verify_domain_cur as _verify_domain_cur,
    verify_domain as verify_domain,
)
from core.storage.operations.settlement_write_fences import (
    _permit_fence as _permit_fence,
    _first_write_fence as _first_write_fence,
    _lock_origin as _lock_origin,
    _lock_original_managed_target as _lock_original_managed_target,
)
from core.storage.operations.settlement_receipts import (
    _read_cur as _read_cur,
    read_receipt as read_receipt,
    _obligations as _obligations,
    _insert_cleanup as _insert_cleanup,
    submit_intent as submit_intent,
)
from core.storage.operations.settlement_disposition import (
    _disposition_cur as _disposition_cur,
    _resource_snapshot as _resource_snapshot,
    write_disposition as write_disposition,
    read_disposition as read_disposition,
    _resource_confirmation_cur as _resource_confirmation_cur,
    confirm_disposition_resources as confirm_disposition_resources,
)
from core.storage.operations.settlement_reconciliation import (
    _superseded_proof as _superseded_proof,
    reconcile_superseded as reconcile_superseded,
    _account_tail_cursor as _account_tail_cursor,
    account_tail_isolated as account_tail_isolated,
    cleanup_blocks_permit as cleanup_blocks_permit,
)
from core.storage.operations.settlement_account_scope import (
    account_tails_isolated as account_tails_isolated,
)
from core.storage.operations.settlement_cleanup_queue import (
    _CLEANUP_SCAN_CURSORS as _CLEANUP_SCAN_CURSORS,
    _CLEANUP_SCAN_LOCK as _CLEANUP_SCAN_LOCK,
    _CLEANUP_IDENTITY_FIELDS as _CLEANUP_IDENTITY_FIELDS,
    mark_cleanup_handoff as mark_cleanup_handoff,
    pending_cleanup as pending_cleanup,
    _cleanup_handoff_ready as _cleanup_handoff_ready,
    _cleanup_read as _cleanup_read,
    _claim_cleanup as _claim_cleanup,
    _complete_cleanup as _complete_cleanup,
    _cleanup_identity as _cleanup_identity,
    cleanup_diagnostics as cleanup_diagnostics,
    has_unfinished_blocking_cleanup as has_unfinished_blocking_cleanup,
    retry_cleanup as retry_cleanup,
)
from core.storage.operations.settlement_resource_cleanup import (
    _CONFIRMED_RESOURCE_RELEASE_SQL as _CONFIRMED_RESOURCE_RELEASE_SQL,
    _resource_release_confirmed as _resource_release_confirmed,
    _resource_release_identity as _resource_release_identity,
    _same_process_owner as _same_process_owner,
    _reconcile_resource_release as _reconcile_resource_release,
    _execute_cleanup as _execute_cleanup,
)
from core.storage.operations.settlement_cleanup_worker import (
    run_cleanup_once as run_cleanup_once,
)
from core.storage.operations.settlement_receipt_cleanup import (
    cleanup_receipt_blocking as cleanup_receipt_blocking,
)

from core.storage.operations.managed_terminal_batch import submit_managed_terminals as submit_managed_terminals
