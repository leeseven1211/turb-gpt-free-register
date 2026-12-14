"""退役功能的持久文件清理清单；只消费已提交事务。"""
from __future__ import annotations


def _allowed_log_path(raw: str) -> Path:
    path = owner.Path(raw)
    if not path.is_absolute():
        raise ValueError("retired_features_log_outside_roots: 日志必须使用绝对路径")
    # 同时核验原路径和解析后的路径，拒绝 .. 或符号链接逃逸。
    resolved = path.resolve()
    roots = (owner.task_log_root().resolve(), *owner.legacy_log_roots())
    if not any(resolved != root and resolved.is_relative_to(root) for root in roots):
        raise ValueError("retired_features_log_outside_roots: 日志不在已配置根目录")
    if resolved.is_dir():
        raise ValueError("retired_features_log_not_file: 拒绝删除目录")
    return resolved


def drain_pending_logs() -> None:
    """只消费已提交清单；逐文件删除并独立提交进度，可在进程重启后继续。"""
    owner.postgres._guard_production_schema()
    table = owner.postgres.qualified(owner._LOG_CLEANUP)
    with owner.postgres.connect(row_factory=owner.dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS name", (table,))
        if not cur.fetchone()["name"]:
            return
        cur.execute(f"SELECT path FROM {table} ORDER BY path")
        paths = [row["path"] for row in cur.fetchall()]
    for raw in paths:
        try:
            path = owner._allowed_log_path(raw)
            path.unlink(missing_ok=True)
        except (OSError, ValueError) as exc:
            with owner.postgres.connect(row_factory=owner.dict_row) as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {table} SET attempts=attempts+1,last_error_code=%s WHERE path=%s",
                            (type(exc).__name__, raw))
            raise RuntimeError("retired_features_log_unlink_failed: 清理失败，待删清单已保留，可重试") from exc
        with owner.postgres.connect(row_factory=owner.dict_row) as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {table} WHERE path=%s", (raw,))


def _schedule_bootstrap_cleanup(conn):
    from config.env_loader import dotenv_loading_disabled, env_path
    # 隔离测试不得读取工作区 .env；显式临时 bootstrap 仍可验证该文件迁移。
    if dotenv_loading_disabled() and not owner.os.getenv("TURB_BOOTSTRAP_ENV_FILE"):
        return
    path = env_path()
    if not path.exists():
        return
    with conn.cursor() as cur:
        cur.execute(f"CREATE TABLE IF NOT EXISTS {owner.postgres.qualified(owner._BOOTSTRAP_CLEANUP)} ("
                    "path TEXT PRIMARY KEY,attempts INTEGER NOT NULL DEFAULT 0,last_error_code TEXT)")
        cur.execute(f"INSERT INTO {owner.postgres.qualified(owner._BOOTSTRAP_CLEANUP)} (path) VALUES (%s) ON CONFLICT DO NOTHING",
                    (str(path.resolve()),))


def _clean_bootstrap(path):
    from config.env_loader import env_file_lock, env_path
    from dotenv.parser import parse_stream
    with env_file_lock():
        if env_path().resolve() != path:
            raise ValueError("retired_features_bootstrap_path_changed")
        original = path.read_bytes()
        text = original.decode("utf-8")
        retained = []
        for binding in parse_stream(owner.io.StringIO(text)):
            raw = binding.original.string
            if binding.error:
                # 无法完整解析的退役赋值不可只删除首行，避免留下多行值或破坏其它配置。
                if owner.re.search(r"(?m)^[ \t]*(?:export[ \t]+)?(?:EXTRACT_LINK_|ACCOUNT_INSPECTION_|BROWSER_USE_|SKYVERN_|CLOAK_)", raw):
                    raise ValueError("retired_features_bootstrap_parse_failed")
            if binding.key and binding.key.startswith(owner.CONFIG_PREFIXES):
                match = owner.re.search(r"(?m)^[ \t]*(?:export[ \t]+)?" + owner.re.escape(binding.key) + r"[ \t]*=", raw)
                if match is None:
                    raise ValueError("retired_features_bootstrap_parse_failed")
                retained.append(raw[:match.start()])
            else:
                retained.append(raw)
        updated = "".join(retained).encode("utf-8")
        if updated != original:
            mode = owner.stat.S_IMODE(path.stat().st_mode)
            descriptor, temporary = owner.tempfile.mkstemp(prefix=f".{path.name}.retired-", dir=path.parent)
            temporary_path = owner.Path(temporary)
            try:
                with owner.os.fdopen(descriptor, "wb") as stream:
                    owner.os.fchmod(stream.fileno(), mode)
                    stream.write(updated)
                    stream.flush()
                    owner.os.fsync(stream.fileno())
                owner.os.replace(temporary_path, path)
            finally:
                temporary_path.unlink(missing_ok=True)
        for key in tuple(owner.os.environ):
            if key.startswith(owner.CONFIG_PREFIXES):
                owner.os.environ.pop(key, None)


def drain_pending_files() -> None:
    """完成已提交的文件清理；任一失败均保留持久标记并向启动方报错。"""
    owner.drain_pending_logs()
    table = owner.postgres.qualified(owner._BOOTSTRAP_CLEANUP)
    with owner.postgres.connect(row_factory=owner.dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS name", (table,))
        if cur.fetchone()["name"]:
            cur.execute(f"SELECT path FROM {table} ORDER BY path")
            paths = [owner.Path(row["path"]) for row in cur.fetchall()]
        else:
            paths = []
    for path in paths:
        try:
            owner._clean_bootstrap(path)
        except (OSError, ValueError) as exc:
            with owner.postgres.connect(row_factory=owner.dict_row) as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {table} SET attempts=attempts+1,last_error_code=%s WHERE path=%s",
                            (type(exc).__name__, str(path)))
            raise RuntimeError("retired_features_bootstrap_cleanup_failed: 启动配置清理失败，可重试") from exc
        with owner.postgres.connect(row_factory=owner.dict_row) as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {table} WHERE path=%s", (str(path),))

    from core.storage.retired_archives import drain_archives
    drain_archives()


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.retired_features as owner
Path = owner.Path
