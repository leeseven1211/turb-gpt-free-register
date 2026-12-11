"""发布测试按职责拆分后仍使用原有扩展 profile。"""

import pytest

from tools import test_profiles


RELEASE_TEST_PATHS = (
    "tests/tools/test_release_checks.py",
    "tests/tools/test_release_runtime_safety.py",
    "tests/tools/test_release_manifest.py",
    "tests/tools/test_release_assets.py",
    "tests/tools/test_release_bootstrap.py",
    "tests/tools/test_release_cli.py",
    "tests/tools/test_release_retired_guard.py",
)


@pytest.mark.parametrize("relative_path", RELEASE_TEST_PATHS)
def test_release_tests_remain_extended_after_module_split(relative_path):
    nodeid = f"{relative_path}::test_release_contract"
    assert test_profiles.classify_node(relative_path, nodeid, is_postgres=False) == "extended"


@pytest.mark.parametrize(("profile", "expected"), [
    ("default", ["-q", "-m", "not extended"]),
    ("extended", ["-q", "-m", "extended"]),
    ("all", ["-q"]),
])
def test_release_split_preserves_profile_selection_policy(profile, expected):
    assert test_profiles.apply_profile(["-q"], profile) == expected
