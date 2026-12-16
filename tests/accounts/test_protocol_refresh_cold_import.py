"""独立进程验证兼容门面的导入和共享函数、异常身份。"""
import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.parametrize("first_module", [
    "core.accounts.liveness.protocol.v3",
    "core.auth.protocol.session_state_steps",
    "core.teams.auth",
    "core.codex.oauth",
])
def test_shared_authentication_facades_cold_import_in_either_order(first_module, tmp_path):
    code = """
import importlib
import sys
importlib.import_module(sys.argv[1])
from core.auth.protocol import auth_steps, session_state_steps
from core.accounts.liveness.protocol import refresh, refresh_support, v2, v3
assert v3.refresh_access_token is refresh.refresh_access_token
assert v3.ProtocolV3AuthError is session_state_steps.ProtocolRefreshAuthError
assert refresh_support.ProtocolRefreshAuthError is session_state_steps.ProtocolRefreshAuthError
assert v2.ProtocolV2AuthError is auth_steps.ProtocolAuthError
for name in ("_cookie_payload", "_restore_cookies", "_verify_identity"):
    assert getattr(v3, name) is getattr(session_state_steps, name)
    assert getattr(refresh_support, name) is getattr(session_state_steps, name)
"""
    bootstrap = tmp_path / "bootstrap.env"
    bootstrap.write_text("", encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, "-c", code, first_module],
        cwd=Path(__file__).resolve().parents[2],
        env={"PATH": os.environ.get("PATH", ""), "PYTHON_DOTENV_DISABLED": "1",
             "TURB_BOOTSTRAP_ENV_FILE": str(bootstrap)},
        capture_output=True, text=True, timeout=30,
    )
    assert completed.returncode == 0, completed.stderr
