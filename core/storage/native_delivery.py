"""Rust 一次性临时交付读取；不作为业务 PostgreSQL 的回退。"""
from pathlib import Path
import sqlite3


def read_accounts(db_path: Path) -> list[dict]:
    """沿用内核 SQLite 协议；文件缺失、不可读或 SQL 失败均返回空集合。"""
    path = Path(db_path)
    if not path.is_file():
        return []
    try:
        connection = sqlite3.connect(str(path), timeout=5)
    except sqlite3.Error:
        return []
    try:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            'SELECT id, email, password, access_token, totp_secret, cookies, status '
            'FROM accounts ORDER BY id',
        ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error:
        return []
    finally:
        connection.close()
