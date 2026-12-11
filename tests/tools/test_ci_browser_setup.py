"""真实 DOM 用例所在 CI 分组必须先准备 Chromium。"""

from tests.tools.test_ci_workflow import job_source


def test_registration_group_installs_browser_before_tests():
    source = job_source("postgres-extended")
    install = source.index("python -m playwright install --with-deps chromium")
    run = source.index("tools/ci/run_tests.py")
    assert install < run
    assert "matrix.name == 'registration-codex'" in source[:install]
    assert "playwright install" not in job_source("frontend")
