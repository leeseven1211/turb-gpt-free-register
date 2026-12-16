"""Regression coverage for test isolation from the developer's local .env."""

import importlib
import os
import json
import subprocess
import sys
from pathlib import Path

from config import account as account_config
from config import env_loader
from config import openai_protocol
from config.schema import CONFIG_SCHEMA
from tools.test_isolated import build_isolated_environment, collect_application_env_keys
from tools import test_isolated


_CONFIG_ENV_KEYS = (
    "OPENAI_PROTOCOL_VERSION",
    "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED",
    "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK",
    "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED",
    "ACCOUNT_TOKEN_REFRESH_DRIVER",
    "ACCOUNT_AUTH_V2_ENABLED",
)


def test_config_defaults_are_loaded_without_project_env_overrides():
    assert {key: os.getenv(key) for key in _CONFIG_ENV_KEYS if os.getenv(key) is not None} == {}
    assert not hasattr(openai_protocol, "OPENAI_PROTOCOL_VERSION")
    assert account_config.ACCOUNT_LIVE_CHECK_BROWSER_ENABLED is False
    assert account_config.ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK is False
    assert account_config.ACCOUNT_AUTH_RAW_CONTEXT_ENABLED is False
    assert not hasattr(account_config, "ACCOUNT_TOKEN_REFRESH_DRIVER")
    assert not hasattr(account_config, "ACCOUNT_AUTH_V2_ENABLED")


def test_unified_runner_removes_all_application_environment_keys():
    project_root = Path(__file__).resolve().parents[2]
    database_url = "postgresql://test:test@127.0.0.1:55432/turb_opt_20260914"
    schema_keys = {field.key for field in CONFIG_SCHEMA.fields}
    poisoned_schema = {key: "schema-poison" for key in schema_keys}
    environment = build_isolated_environment(
        {
            **poisoned_schema,
            "OPENAI_PROTOCOL_VERSION": "poison",
            "ROXY_API_TOKEN": "private-poison",
            "DATABASE_URL": "postgresql://test:test@127.0.0.1:55432/turb_console",
            "CUSTOM_TEST_VALUE": "preserve",
        },
        database_url=database_url,
        schema="test_runner_isolation",
        project_root=project_root,
    )

    # The registry is an independent truth source. Do not derive the expected
    # set from collect_application_env_keys itself: that would let a scanner
    # regression silently redefine what “isolated” means.
    assert len(schema_keys) >= 200
    assert schema_keys.isdisjoint(environment)
    reset_keys = {
        "DATABASE_URL",
        "TURB_DB_SCHEMA",
        "ACCOUNT_TASK_DB_SCHEMA",
        "OPERATION_TASK_DB_SCHEMA",
        "TURB_ALLOW_PRODUCTION_DB",
        "PYTHON_DOTENV_DISABLED",
        "PYTHONDONTWRITEBYTECODE",
        "PYTHONHASHSEED",
        "COMPAT_EXPORT_MODE",
        "PYTHONPATH",
        "TURB_TEST_DATABASE_LABEL",
    }
    leaked = (collect_application_env_keys(project_root) & set(environment)) - reset_keys
    assert leaked == set()
    assert environment["CUSTOM_TEST_VALUE"] == "preserve"
    assert environment["DATABASE_URL"] == database_url
    assert environment["PYTHON_DOTENV_DISABLED"] == "1"


def test_retired_protocol_version_environment_does_not_restore_config(monkeypatch):
    with monkeypatch.context() as context:
        context.setenv("OPENAI_PROTOCOL_VERSION", "v2")
        importlib.reload(openai_protocol)
        assert not hasattr(openai_protocol, "OPENAI_PROTOCOL_VERSION")
    importlib.reload(openai_protocol)
    assert not hasattr(openai_protocol, "OPENAI_PROTOCOL_VERSION")


def test_isolated_runner_clears_defaults_for_generated_fields_without_importing_schema(tmp_path):
    directory = tmp_path / "config"
    directory.mkdir()
    (directory / "schema.py").write_text(
        'raise AssertionError("测试入口不得导入业务配置")\n'
        'CONCURRENCY_WORKER_DEFAULTS = {"SYNTHETIC_GENERATED_WORKERS": 3}\n'
        '_DEFAULTS = {**CONCURRENCY_WORKER_DEFAULTS}\n'
        '_FIELD_DEFINITIONS = [{"key": key} for key in CONCURRENCY_WORKER_DEFAULTS]\n',
        encoding="utf-8",
    )
    data = directory / "schema_data"
    data.mkdir()
    (data / "defaults.py").write_text(
        'raise AssertionError("测试入口不得导入业务配置")\n'
        'BROWSER_DEFAULTS = {"SYNTHETIC_DATA_DEFAULT": True}\n',
        encoding="utf-8",
    )
    (data / "fields.py").write_text(
        'raise AssertionError("测试入口不得导入业务配置")\n'
        'BROWSER_FIELDS = [{"key": "SYNTHETIC_DATA_FIELD"}]\n',
        encoding="utf-8",
    )
    synthetic_keys = {"SYNTHETIC_GENERATED_WORKERS", "SYNTHETIC_DATA_DEFAULT", "SYNTHETIC_DATA_FIELD"}
    environment = build_isolated_environment(
        {**dict.fromkeys(synthetic_keys, "poison"), "CUSTOM_TEST_VALUE": "preserve"},
        database_url="postgresql://test:test@127.0.0.1:55432/turb_opt_20260914",
        schema="test_generated_env_isolation",
        project_root=tmp_path,
    )
    assert synthetic_keys.isdisjoint(environment)
    assert environment["CUSTOM_TEST_VALUE"] == "preserve"


def test_isolated_runner_removes_runtime_identity_and_shared_directory():
    keys = ("TURB_RUNTIME_MODE", "TURB_RUNTIME_DIR", "TURB_INSTANCE_ID")
    environment = build_isolated_environment(
        dict.fromkeys(keys, "synthetic-private-runtime"),
        database_url="postgresql://test:test@127.0.0.1:55432/turb_opt_20260914",
        schema="test_runtime_bootstrap_isolation",
        project_root=Path(__file__).resolve().parents[2],
    )
    assert set(keys).isdisjoint(environment)


def test_locked_runner_ignores_decoy_dotenv(monkeypatch, tmp_path):
    decoy = tmp_path / ".env"
    decoy.write_text(
        "TURB_DECOY_SENTINEL=must-not-load\nOPENAI_PROTOCOL_VERSION=decoy-v2\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("TURB_DECOY_SENTINEL", raising=False)
    monkeypatch.delenv("OPENAI_PROTOCOL_VERSION", raising=False)
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setattr(env_loader, "_ENV_PATH", decoy)
    monkeypatch.setattr(env_loader, "_LOADED", False)

    env_loader.load_env(override=True)

    assert os.getenv("TURB_DECOY_SENTINEL") is None
    assert os.getenv("OPENAI_PROTOCOL_VERSION") is None
    importlib.reload(openai_protocol)
    assert not hasattr(openai_protocol, "OPENAI_PROTOCOL_VERSION")


def test_isolated_runner_profile_defaults_to_default_and_consumes_option():
    parser = test_isolated.build_parser()

    default = parser.parse_args([])
    assert default.profile == "default"

    extended = parser.parse_args(["--profile", "extended", "--", "-q"])
    assert extended.profile == "extended"
    assert extended.pytest_args == ["--", "-q"]


def test_isolated_runner_script_entrypoint_imports_profile_module():
    project_root = Path(__file__).resolve().parents[2]
    environment = {
        **os.environ,
        "DATABASE_URL": "postgresql://test:test@127.0.0.1:55432/turb_opt_20260914",
        "PYTHON_DOTENV_DISABLED": "1",
    }
    environment.pop("PYTHONPATH", None)
    completed = subprocess.run(
        [sys.executable, "tools/test_isolated.py", "--dry-run"],
        cwd=project_root,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert json.loads(completed.stdout)["ok"] is True
