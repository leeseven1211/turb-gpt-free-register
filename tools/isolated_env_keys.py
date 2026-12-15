"""静态采集测试子进程需要清除的应用环境变量。"""
from __future__ import annotations

import ast
import re
from pathlib import Path


_ENV_HELPERS = {
    "env_str",
    "env_bool",
    "env_int",
    "env_float",
    "env_list",
    "env_value",
    # The centralized schema is the source of defaults for most config
    # modules.  Keep this in the AST scanner so test entrypoint sanitization
    # does not depend on importing config (which could load dotenv).
    "schema_default",
}
_ENV_METHODS = {"get", "pop", "setdefault"}
_SAFE_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SCHEMA_KEY_MAPPINGS = {"CONCURRENCY_WORKER_DEFAULTS", "_DEFAULTS", "LEGACY_ENV_OVERRIDE_TYPES"}

# These names are outside config/*.py but still affect test process behavior.
_PROCESS_ENV_KEYS = {
    "AUTH_CODE",
    "ACCOUNT_TASK_DB_SCHEMA",
    "AT_AUTO_REFRESH_ENABLED",
    "AT_REFRESH_BEFORE_HOURS",
    "AT_REFRESH_INITIAL_DELAY_SECONDS",
    "AT_REFRESH_MAX_PER_CYCLE",
    "AT_REFRESH_SCAN_INTERVAL_SECONDS",
    "COMPAT_EXPORT_DEBOUNCE_SECONDS",
    "COMPAT_EXPORT_MODE",
    "DATABASE_URL",
    "EXTRA_ARGS",
    "EMAIL_BUTLER_RISK_SCAN_INITIAL_DELAY_SECONDS",
    "EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS",
    "EMAIL_BUTLER_RISK_SCAN_INTERVAL_SECONDS",
    "FLASK_SECRET_KEY",
    "HOST",
    "ICLOUD_HME_IMAP_RETRY_ATTEMPTS",
    "OPEN_BROWSER",
    "PORT",
    "PYTHONPATH",
    "TASK_RUN_LOG_ROOT",
    "TURB_ALLOW_PRODUCTION_DB",
    "TURB_DB_POOL_MAX",
    "TURB_DB_SCHEMA",
    "TURB_RUNTIME_MODE",
    "TURB_RUNTIME_DIR",
    "TURB_BOOTSTRAP_ENV_FILE",
    "TURB_LEGACY_LOG_ROOTS",
    "TURB_INSTANCE_ID",
    "TURB_TEST_DATABASE_LABEL",
    "OPERATION_TASK_DB_SCHEMA",
    "VERBOSE",
    "WEB_AUTH_CODE",
    "WEBUI_AUTH_CODE",
    "WEBUI_SESSION_SECRET",
}


class TestEnvironmentError(RuntimeError):
    """Raised when the unified test environment is unsafe or incomplete."""


def _constant_string(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _attribute_path(node: ast.AST) -> tuple[str, ...]:
    parts: list[str] = []
    current = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if isinstance(current, ast.Name):
        parts.append(current.id)
    return tuple(reversed(parts))


def _assigned_env_key_names(node: ast.Assign | ast.AnnAssign) -> set[str]:
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    names: set[str] = set()
    for target in targets:
        if not isinstance(target, ast.Name):
            continue
        value = node.value
        if target.id == "SECRET_ENV_KEYS" and isinstance(value, ast.Dict):
            names.update(
                key_text
                for item in value.keys
                if (key_text := _constant_string(item)) is not None
            )
        if target.id.endswith("ENV_KEYS") and isinstance(value, (ast.Tuple, ast.List, ast.Set)):
            names.update(
                value_text
                for item in value.elts
                if (value_text := _constant_string(item)) is not None
            )
    return names


def _collect_from_python(path: Path) -> set[str]:
    """Extract configuration key names without importing application modules."""
    try:
        return _extract_keys(path, path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise TestEnvironmentError(f"无法扫描配置环境变量 {path}: {exc}") from exc


def _extract_keys(path: Path, text: str) -> set[str]:
    """对内容摘要所对应的同一份源码提取键名。"""
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        raise TestEnvironmentError(f"无法扫描配置环境变量 {path}: {exc}") from exc

    config_schema = (
        (path.name == "schema.py" and path.parent.name == "config")
        or (path.parent.name == "schema_data" and path.parent.parent.name == "config")
    )
    keys: set[str] = set()
    for statement in ast.walk(tree):
        if isinstance(statement, (ast.Assign, ast.AnnAssign)):
            keys.update(_assigned_env_key_names(statement))
            # 动态字段的默认值表也属于配置声明，不能依赖每个键都有 schema_default 调用。
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            target_names = {
                target.id for target in targets if isinstance(target, ast.Name)
            }
            if config_schema:
                if _SCHEMA_KEY_MAPPINGS.intersection(target_names) or any(
                    name.endswith("_DEFAULTS") for name in target_names
                ):
                    for item in ast.walk(statement.value):
                        if not isinstance(item, ast.Dict):
                            continue
                        keys.update(
                            key_text
                            for key in item.keys
                            if (key_text := _constant_string(key)) is not None
                        )
        if config_schema and isinstance(statement, ast.Dict):
            # 只在配置 schema 里收集字段字典，避免误收普通业务记录里的 key。
            for key, value in zip(statement.keys, statement.values):
                if _constant_string(key) == "key":
                    field_key = _constant_string(value)
                    if field_key:
                        keys.add(field_key)
        if not isinstance(statement, ast.Call):
            continue

        function_path = _attribute_path(statement.func)
        function_name = function_path[-1] if function_path else ""
        if function_name in _ENV_HELPERS and statement.args:
            key = _constant_string(statement.args[0])
            if key:
                keys.add(key)

        if function_name == "apply_env_overrides" and len(statement.args) >= 2:
            schema = statement.args[1]
            if isinstance(schema, ast.Dict):
                keys.update(
                    key_text
                    for item in schema.keys
                    if (key_text := _constant_string(item)) is not None
                )

        if function_path == ("os", "getenv") or function_path[-2:] == ("os", "getenv"):
            if statement.args:
                key = _constant_string(statement.args[0])
                if key:
                    keys.add(key)
        if len(function_path) >= 3 and function_path[-3:-1] == ("os", "environ") and function_name in _ENV_METHODS:
            if statement.args:
                key = _constant_string(statement.args[0])
                if key:
                    keys.add(key)

    for statement in ast.walk(tree):
        if not isinstance(statement, ast.Subscript):
            continue
        if _attribute_path(statement.value)[-2:] != ("os", "environ"):
            continue
        slice_node = statement.slice
        key = _constant_string(slice_node)
        if key:
            keys.add(key)
    return {key for key in keys if _SAFE_IDENTIFIER.fullmatch(key)}


def _python_files(root: Path) -> list[Path]:
    paths: list[Path] = []
    for relative in ("config", "core", "webui"):
        directory = root / relative
        if directory.is_dir():
            paths.extend(sorted(directory.rglob("*.py")))
    for relative in ("main.py", "web.py"):
        path = root / relative
        if path.is_file():
            paths.append(path)
    return paths


def collect_application_env_keys(root: Path | str) -> set[str]:
    """Return all statically discoverable application environment keys."""
    project_root = Path(root).resolve()
    keys = set(_PROCESS_ENV_KEYS)
    for path in _python_files(project_root):
        keys.update(_collect_from_python(path))
    return keys
