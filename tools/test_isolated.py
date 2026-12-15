#!/usr/bin/env python3
"""Run the test suite with explicit configuration and database isolation.

The entrypoint never loads the project ``.env``. It removes application
configuration inherited from the shell, preserves only a caller-supplied test
database, probes that database before pytest starts, and then launches pytest
in a subprocess. Tests that intentionally exercise an environment override can
still use ``patch.dict(os.environ, ...)`` inside the pytest process.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

if __name__ == "__main__":
    # 直接执行脚本时，校验测试连接之前就需要加载项目存储层。
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.isolated_env_keys import TestEnvironmentError, _SAFE_IDENTIFIER, collect_application_env_keys
from tools.local_validation.env_index import scan_keys
from tools.local_validation.resources import classify_targets
from tools.local_validation.slots import ScheduleError, instance_port, reserve, run_child
from tools.local_validation.timing import RunTiming
from tools.test_profiles import PROFILES, apply_profile


_PRODUCTION_DATABASES = {"turb_console"}


def _fallback_conninfo(raw: str) -> dict[str, str]:
    """Parse the small conninfo subset needed if psycopg is unavailable."""
    if "://" in raw:
        parsed = urlsplit(raw)
        values: dict[str, str] = {}
        if parsed.hostname:
            values["host"] = unquote(parsed.hostname)
        if parsed.port is not None:
            values["port"] = str(parsed.port)
        path_name = unquote((parsed.path or "").lstrip("/").split("/", 1)[0])
        if path_name:
            values["dbname"] = path_name
        for key, query_values in parse_qs(parsed.query, keep_blank_values=True).items():
            lowered = key.lower()
            if lowered in {"dbname", "database"} and query_values:
                values["dbname"] = unquote(query_values[-1])
        return values

    values = {}
    for token in shlex.split(raw):
        if "=" not in token:
            continue
        key, value = token.split("=", 1)
        lowered = key.strip().lower()
        if lowered in {"host", "port", "dbname", "database"}:
            values["dbname" if lowered == "database" else lowered] = unquote(value)
    return values


def parse_conninfo(database_url: str) -> dict[str, str]:
    """Parse a PostgreSQL DSN so query overrides and escaped names are honored.

    ``psycopg`` delegates to libpq-compatible parsing and is preferred. The
    fallback only exists for unit tests that import this helper without the
    optional driver installed; it never reads a dotenv file.
    """
    raw = str(database_url or "").strip()
    if not raw:
        return {}
    from core.storage.maintenance.conninfo import parse_parameters
    return parse_parameters(raw, fallback=_fallback_conninfo)


def _database_name(database_url: str) -> str:
    parsed = parse_conninfo(database_url)
    return unquote(str(parsed.get("dbname") or parsed.get("database") or "")).strip().lower()


def validate_test_database_url(database_url: str) -> str:
    """Validate a test DSN and return a redacted ``host:port/database`` label."""
    raw = str(database_url or "").strip()
    try:
        uri = urlsplit(raw)
        conninfo = parse_conninfo(raw)
    except (ValueError, TypeError) as exc:
        raise TestEnvironmentError("DATABASE_URL 不是有效的 PostgreSQL 连接") from exc
    name = _database_name(raw)
    scheme = uri.scheme.lower()
    host = str(conninfo.get("host") or uri.hostname or "").strip().lower()
    if scheme not in {"postgres", "postgresql"} and "://" in raw:
        raise TestEnvironmentError("DATABASE_URL 必须是 PostgreSQL 测试连接")
    if not host or not name:
        raise TestEnvironmentError("DATABASE_URL 必须是带主机和数据库名的 PostgreSQL 测试连接")
    if name in _PRODUCTION_DATABASES:
        raise TestEnvironmentError(f"拒绝测试连接生产数据库 {name!r}")
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise TestEnvironmentError("测试数据库必须连接本机 PostgreSQL 服务")
    try:
        port = int(str(conninfo.get("port") or uri.port or 5432))
    except (TypeError, ValueError) as exc:
        raise TestEnvironmentError("DATABASE_URL 的 PostgreSQL 端口无效") from exc
    if not 1 <= port <= 65535:
        raise TestEnvironmentError("DATABASE_URL 的 PostgreSQL 端口无效")
    return f"{host}:{port}/{name}"


def _validate_schema(schema: str) -> str:
    value = str(schema or "").strip()
    if not _SAFE_IDENTIFIER.fullmatch(value) or not value.startswith("test_"):
        raise TestEnvironmentError("TURB_DB_SCHEMA 必须是以 test_ 开头的独立测试 schema")
    return value


def build_isolated_environment(
    source_environment: dict[str, str] | None = None,
    *,
    database_url: str | None = None,
    schema: str | None = None,
    project_root: Path | str,
) -> dict[str, str]:
    """Build a sanitized subprocess environment without reading ``.env``."""
    environment, _ = _prepare_environment(
        source_environment, database_url, schema, Path(project_root).resolve(),
    )
    return environment


def _prepare_environment(
    source_environment: dict[str, str] | None,
    database_url: str | None,
    schema: str | None,
    root: Path,
    timing: RunTiming | None = None,
    index_mode: str = "off",
) -> tuple[dict[str, str], int]:
    source = dict(os.environ if source_environment is None else source_environment)
    configured_database = str(database_url if database_url is not None else source.get("DATABASE_URL") or "").strip()
    database_label = validate_test_database_url(configured_database)
    configured_schema = _validate_schema(schema or source.get("TURB_DB_SCHEMA") or f"test_runner_{os.getpid()}")
    if timing is None:
        application_env_keys = collect_application_env_keys(root)
    else:
        with timing.phase("scan_ms"):
            application_env_keys = scan_keys(root, index_mode)

    env = {
        key: value
        for key, value in source.items()
        if key not in application_env_keys
    }
    env.update(
        {
            "DATABASE_URL": configured_database,
            "TURB_DB_SCHEMA": configured_schema,
            "ACCOUNT_TASK_DB_SCHEMA": configured_schema,
            "TURB_ALLOW_PRODUCTION_DB": "0",
            "PYTHON_DOTENV_DISABLED": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONHASHSEED": "0",
            "COMPAT_EXPORT_MODE": "off",
            "PYTHONPATH": str(root),
        }
    )
    # Keep this local value in the function for easier inspection in callers
    # without ever returning the original DSN or printing it.
    env["TURB_TEST_DATABASE_LABEL"] = database_label
    return env, len(application_env_keys)


def _probe_database(environment: dict[str, str]) -> None:
    """Run one SELECT 1 against the explicitly selected non-production DB."""
    validate_test_database_url(environment["DATABASE_URL"])
    _validate_schema(environment["TURB_DB_SCHEMA"])
    from tests.storage_support.isolated_probe import probe_database

    probe_database(environment, error_type=TestEnvironmentError)


def _pytest_command(arguments: list[str]) -> list[str]:
    values = list(arguments)
    if values and values[0] == "--":
        values.pop(0)
    if not values:
        values = ["-q"]
    if len(values) >= 2 and values[:2] == ["-m", "pytest"]:
        return [sys.executable, *values]
    return [sys.executable, "-m", "pytest", *values]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="在独立 PostgreSQL 与无 dotenv 环境中运行 pytest")
    parser.add_argument("--database-url", help="独立测试数据库 DSN；默认读取已存在的进程环境")
    parser.add_argument("--schema", help="测试 schema，必须以 test_ 开头")
    parser.add_argument("--env-index", choices=("off", "compare", "use"), default="off",
                        help="环境键索引模式，默认关闭")
    parser.add_argument("--local-schedule", action="store_true", help="协调本机同端口的测试并发")
    parser.add_argument("--timing", action="store_true", help="将阶段耗时写入本地诊断目录")
    parser.add_argument("--dry-run", action="store_true", help="只校验环境，不启动 pytest")
    parser.add_argument("--profile", choices=PROFILES, default="default", help="pytest 测试 profile")
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER, help="传给 pytest 的参数")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    timing = RunTiming(root, args.profile, args.timing, args.pytest_args)
    try:
        with ExitStack() as stack:
            code, status = _execute(args, root, timing, stack)
    except ScheduleError as exc:
        print(f"本地测试调度失败，{exc}", file=sys.stderr)
        code, status = 2, "schedule_error"
    except KeyboardInterrupt:
        timing.finish(130, "interrupted")
        raise
    except Exception:
        timing.finish(1, "error")
        raise
    timing.finish(code, status)
    return code


def _execute(args: argparse.Namespace, root: Path, timing: RunTiming, stack: ExitStack) -> tuple[int, str]:
    failure = "environment_error"
    try:
        environment, key_count = _prepare_environment(
            None, args.database_url, args.schema, root, timing, args.env_index,
        )
        if args.dry_run:
            print(json.dumps({
                "ok": True,
                "dotenv_disabled": environment["PYTHON_DOTENV_DISABLED"] == "1",
                "schema": environment["TURB_DB_SCHEMA"],
                "database": environment["TURB_TEST_DATABASE_LABEL"],
                "application_env_keys_removed": key_count,
            }, ensure_ascii=False, sort_keys=True))
            return 0, "dry_run"
        lease = None
        if args.local_schedule:
            kind = classify_targets(args.pytest_args)
            if environment.get("PYTEST_ADDOPTS") or environment.get("PYTEST_PLUGINS"):
                kind = "exclusive"
            port = instance_port(parse_conninfo(environment["DATABASE_URL"]), environment)
            timing.phases["resource"] = kind
            with timing.phase("queue_ms"):
                lease = stack.enter_context(reserve(kind, port=port))
        failure = "probe_error"
        with timing.phase("probe_ms"):
            _probe_database(environment)
    except TestEnvironmentError as exc:
        print(f"isolated test environment failed: {exc}", file=sys.stderr)
        return 2, failure

    try:
        profile_args = apply_profile(args.pytest_args, args.profile)
    except ValueError as exc:
        print(f"isolated test profile failed: {exc}", file=sys.stderr)
        return 2, "profile_error"
    command = _pytest_command(profile_args)
    with timing.phase("pytest_process_ms"):
        if lease is None:
            code = int(subprocess.run(command, cwd=root, env=environment, check=False).returncode)
        else:
            code = run_child(command, root, environment, lease)
    print(json.dumps({
        "elapsed_seconds": round(time.monotonic() - timing.started, 3),
        "profile": args.profile,
        "returncode": code,
    }, sort_keys=True))
    if lease is not None and (code < 0 or code in {129, 130, 143}):
        return code, "interrupted"
    return code, "completed" if code == 0 else "pytest_error"


if __name__ == "__main__":
    raise SystemExit(main())
