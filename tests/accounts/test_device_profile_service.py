"""档案状态判断不暴露私密数据，也不从其他来源补值。"""
from copy import deepcopy

import pytest

from core.accounts.device_profile_service import profile_status


def _complete():
    return {
        "device_id": "fixture",
        "browser_profile": {
            "screen_width": 1, "screen_height": 1, "device_pixel_ratio": 1.5,
            "hardware_concurrency": 1, "device_memory": 1, "js_heap_size_limit": 1,
        },
    }


@pytest.mark.parametrize("value", [None, [], False, "unexpected"])
def test_unavailable_is_not_proof_of_absence(value):
    assert profile_status(value) == "unavailable"


@pytest.mark.parametrize("value", [None, 0, -1, False, True, "1", float("inf"), float("nan"), 10**400])
def test_invalid_value_never_completed_from_secondary(value):
    profile = _complete()
    profile["secondary_profiles"] = {"rust": _complete()}
    for key in profile["browser_profile"]:
        invalid = deepcopy(profile)
        invalid["browser_profile"][key] = value
        assert profile_status(invalid) == "incomplete"


def test_status_does_not_change_or_log_private_details(caplog):
    profile = _complete()
    profile["source"] = "private-source"
    original = deepcopy(profile)
    assert profile_status(profile) == "complete"
    assert profile == original
    for device_id in (" ", None, 123):
        assert profile_status({**profile, "device_id": device_id}) == "incomplete"
    assert "private-source" not in caplog.text
    assert "fixture" not in caplog.text
