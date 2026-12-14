"""离线控制台复用唯一存储实现，独立交付不依赖 Turb 或第三方依赖。"""
import json
from pathlib import Path
import subprocess
import sys

from tests.storage_support.native_webui import create_delivery
from tools.maintenance.package_native_webui import package_webui


def test_standalone_export_preserves_readonly_account_and_token_protocol(tmp_path):
    target = package_webui(tmp_path / "standalone")
    database = target / "synthetic.db"
    create_delivery(database)
    code = """
import json, sys
sys.path.insert(0, 'webui')
import app
from pathlib import Path
path = Path('synthetic.db')
print(json.dumps({'accounts': app.fetch_accounts(path), 'token': app._token_for(path, 'synthetic@example.test'),
                  'missing': app.fetch_accounts(Path('absent.db')), 'runner': app.RUNNER.status()['running']}))
"""
    completed = subprocess.run([sys.executable, "-I", "-B", "-c", code], cwd=target,
                               check=True, text=True, capture_output=True)
    result = json.loads(completed.stdout)
    assert result["accounts"] == [{"id": 1, "email": "synthetic@example.test", "status": "success",
                                  "has_at": True, "created_at": 12, "updated_at": 34}]
    assert result["token"] == "synthetic-token"
    assert result["missing"]["ok"] is False
    assert result["runner"] is False
    assert not list(target.rglob("webui_config.json"))
