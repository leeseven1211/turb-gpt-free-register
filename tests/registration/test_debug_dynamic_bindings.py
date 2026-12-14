"""拆分后的调试实现继续使用原入口的动态回调与共享状态。"""
import subprocess
import sys
from unittest.mock import patch

from core.registration import debug


def test_internal_session_module_can_be_imported_before_compatibility_entry():
    subprocess.run(
        [sys.executable, "-B", "-c", "import core.registration.debug_session"],
        check=True, capture_output=True, text=True,
    )


def test_session_uses_clock_and_storage_callback_patched_on_original_entry():
    with patch.object(debug, "_now_iso", return_value="synthetic-time"), \
            patch.object(debug, "patch_job", return_value=True) as save:
        session = debug.RegistrationDebugSession({"id": 7}, capture_mode="failure_only")
        session._patch_job(debug_state="pending")
    assert session.started_at == "synthetic-time"
    save.assert_called_once_with(7, debug_state="pending")


def test_artifact_budget_updates_the_shared_state_owned_by_original_entry(tmp_path):
    with patch.object(debug, "_ARTIFACT_ROOT", tmp_path), \
            patch.object(debug, "_BUDGET_CACHE_ROOT", ""), \
            patch.object(debug, "_BUDGET_CACHE_AT", 0.0), \
            patch.object(debug, "_BUDGET_CACHE_BYTES", 0), \
            patch.object(debug.time, "monotonic", return_value=8.0), \
            patch.object(debug, "_dir_size", return_value=19) as size:
        assert debug._cached_artifact_size() == 19
        assert debug._BUDGET_CACHE_ROOT == str(tmp_path.resolve())
        assert debug._BUDGET_CACHE_AT == 8.0
        assert debug._BUDGET_CACHE_BYTES == 19
        assert debug._cached_artifact_size() == 19
        size.assert_called_once_with(tmp_path)


def test_exported_class_annotations_preserve_legacy_names_and_runtime_resolution():
    import inspect
    from typing import get_type_hints

    assert inspect.signature(debug.current_session).return_annotation == "RegistrationDebugSession | None"
    assert get_type_hints(debug.current_session)["return"] == debug.RegistrationDebugSession | None
    assert get_type_hints(debug._RoxyTargetCollector.__init__)["owner"] is debug.RoxyCDPCollector
    assert get_type_hints(debug.RoxyCDPCollector.__init__)["session"] is debug.RegistrationDebugSession
