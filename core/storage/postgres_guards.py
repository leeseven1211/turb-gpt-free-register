"""数据库和测试 schema 的连接保护。"""
from __future__ import annotations

import os
import sys


def _database_name(url: str) -> str:
    from urllib.parse import urlparse
    try:
        return (urlparse(url).path or "").lstrip("/").strip()
    except Exception:
        return ""


def _guard_production_database(url: str) -> None:
    name = owner._database_name(url)
    if name not in owner._PRODUCTION_DATABASES:
        return
    if os.getenv("TURB_ALLOW_PRODUCTION_DB") == "1":
        return
    raise SystemExit(
        f"拒绝连接生产数据库 {name!r}：当前环境没有声明允许。\n"
        "生产环境请在 .env 中加上：TURB_ALLOW_PRODUCTION_DB=1\n"
        "开发/测试请指向独立库，例如：DATABASE_URL=...:55432/turb_dev"
    )


def _guard_production_schema() -> None:
    """测试进程严禁碰生产 schema。

    这不是"判断数据库是否可用"（那种嗅探会导致静默降级、两份副本分叉），
    而是一道只会响亮报错的护栏：测试要么显式指向临时 schema，要么直接失败。
    """
    if "unittest" not in sys.modules:
        return
    if owner.schema_name() == "public":
        raise RuntimeError(
            "测试进程不允许使用 public schema（会写坏真实账号数据）。\n"
            "请让用到数据库的测试继承 tests.support_pg.PostgresTestCase，"
            "或运行测试时设置 TURB_DB_SCHEMA=test_xxx。"
        )


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.postgres as owner
