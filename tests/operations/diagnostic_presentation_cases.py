"""公开诊断卡片的纯展示与兼容映射契约。"""
from copy import deepcopy
from unittest.mock import Mock, sentinel
from core.operations.progress import build_progress_snapshot
from core.operations.query_service import public_operation_record


def test_detailed_terminal_card_uses_bound_operation_identity_and_keeps_unmapped_fallback():
    from core.operations.diagnostics import normalize_diagnostic
    from webui.presentation.job_rows import _compact_job_for_list

    legacy = {'id': 19, 'job_type': 'registration', 'status': 'failed', 'error_message': '归档失败',
              'progress_steps': {'email_otp': {'state':'failed', 'started_at':'2026-10-19T08:00:01',
                                               'completed_at':'2026-10-19T08:00:04', 'duration_ms':3000}}}
    fallback = _compact_job_for_list(legacy)['progress']
    assert (fallback['task_id'], fallback['run_id']) == (0, 19)
    diagnostic = normalize_diagnostic(
        context={'task_type': 'registration', 'task_id': 150, 'run_id': 301, 'status': 'failed'},
        observation={'primary': {'reason_code': 'internal.storage'}}, evidence=[], legacy={},
    )
    mapped = {**legacy, 'operation_task_id': 150, 'operation_run_id': 301, 'diagnostic': diagnostic,
              'diagnostic_state': 'ready', 'diagnostic_revision': 1}
    progress = _compact_job_for_list(mapped, public_status=True)['progress']
    assert (progress['task_id'], progress['run_id']) == (150, 301)
    assert (str(progress['task_id']), str(progress['run_id'])) == (
        progress['diagnostic']['scope']['task_id'], progress['diagnostic']['scope']['run_id'])
    assert progress['failure']['reason_code'] == 'internal.storage'
    auth = next(step for step in progress['main_steps'] if step['id'] == 'authenticate')
    otp = next(child for child in auth['children'] if child['id'] == 'email_otp')
    assert otp['duration_ms'] == 3000


def test_stale_record_preserves_raw_message_without_reasserting_old_cause():
    run = {
        'id': 3, 'task_id': 1, 'task_type': 'maintenance', 'status': 'failed',
        'diagnostic_state': 'stale', 'diagnostic_revision': 2,
        'diagnostic': {'primary': {'reason_code': 'internal.storage'}},
        'error_message': '原始记录已经更正', 'failure_stage': 'storage', 'failure_event_id': 7,
        'error_info': {'code': 'internal.storage'}, 'progress_stage': 'complete',
    }
    original = deepcopy(run)
    item = public_operation_record(run)
    progress = build_progress_snapshot(1, 3, 'maintenance', run, [])
    assert item['diagnostic_state'] == progress['diagnostic_state'] == 'stale'
    assert item['diagnostic_revision'] == progress['diagnostic_revision'] == 2
    assert item['diagnostic'] is progress['diagnostic'] is None
    assert item['error_info'] is item['failure_stage'] is item['failure_event_id'] is None
    assert progress['failure']['message'] == item['error_message'] == original['error_message']
    assert all(progress['failure'].get(key) is None for key in ('step_id', 'stage', 'event_id', 'reason_code', 'error_info'))
    assert run == original


def test_compatibility_sync_resolves_current_account_projection(monkeypatch):
    from core.storage.operations import projection, store

    initial = Mock(return_value=sentinel.initial_result)
    monkeypatch.setattr(projection, 'sync_account_task', initial)
    assert store.sync_account_task(17) is sentinel.initial_result
    initial.assert_called_once_with(17, diagnostic=None)

    current = Mock(return_value=sentinel.current_result)
    diagnostic = {'primary': {'reason_code': 'internal.storage'}}
    monkeypatch.setattr(projection, 'sync_account_task', current)
    assert store.sync_account_task(19, diagnostic=diagnostic) is sentinel.current_result
    current.assert_called_once_with(19, diagnostic=diagnostic)
    assert current.call_args.kwargs['diagnostic'] is diagnostic
    initial.assert_called_once()


def test_saved_progress_diagnostic_skips_legacy_failure_inference(monkeypatch):
    from core.operations import progress
    from core.operations.diagnostics import normalize_diagnostic

    diagnostic = normalize_diagnostic(
        context={'task_type': 'maintenance', 'task_id': 1, 'run_id': 3, 'status': 'failed'},
        observation={'primary': {'reason_code': 'internal.storage'}}, evidence=[], legacy={},
    )
    def forbidden(*args, **kwargs):
        raise AssertionError('已保存诊断不得重新推导失败原因')
    monkeypatch.setattr(progress, '_failure', forbidden)
    snapshot = build_progress_snapshot(1, 3, 'maintenance', {
        'id': 3, 'status': 'failed', 'diagnostic_state': 'ready',
        'diagnostic_revision': 1, 'diagnostic': diagnostic,
    }, [])
    assert snapshot['failure']['reason_code'] == 'internal.storage'


def test_registration_slot_displays_latest_attempt_over_older_active():
    from core.registration.batch_progress import group_progress_batch

    attempts = [
        {'id': 1, 'batch_id': 'latest', 'retry_attempt': 0, 'status': 'running'},
        {'id': 2, 'batch_id': 'latest', 'root_job_id': 1, 'retry_attempt': 1, 'status': 'failed'},
    ]
    assert group_progress_batch(attempts).current[0]['id'] == 2
