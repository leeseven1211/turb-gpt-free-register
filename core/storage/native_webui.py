"""独立 sentinel-rs 控制台的只读 SQLite 交付协议；不访问业务 PostgreSQL。"""
from pathlib import Path
import sqlite3
import urllib.parse


class ReadError(RuntimeError):
    """保留离线内核读错误；不返回任何数据库会话。"""


def _db_uri(path: Path) -> str:
    return "file:" + urllib.parse.quote(str(path).replace("\\", "/")) + "?mode=ro"


def fetch_accounts(db_path: Path) -> list | dict:
    if not db_path.is_file():
        return {"ok": False, "error": f"数据库不存在: {db_path}"}
    try:
        conn = sqlite3.connect(_db_uri(db_path), uri=True, timeout=5)
    except sqlite3.Error as exc:
        return {"ok": False, "error": f"打开数据库失败: {exc}"}
    try:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, email, status, access_token, created_at, updated_at "
            "FROM accounts ORDER BY id"
        ).fetchall()
    except sqlite3.Error as exc:
        conn.close()
        return {"ok": False, "error": f"读取 accounts 表失败: {exc}"}
    conn.close()

    accounts = []
    for row in rows:
        token = (row["access_token"] or "").strip()
        accounts.append({
            "id": row["id"],
            "email": row["email"],
            "status": row["status"],
            "has_at": bool(token),
            "created_at": int(row["created_at"] or 0),
            "updated_at": int(row["updated_at"] or 0),
        })
    return accounts


def token_for(db_path: Path, email: str) -> str:
    try:
        conn = sqlite3.connect(_db_uri(db_path), uri=True, timeout=5)
    except sqlite3.Error as exc:
        raise ReadError(str(exc)) from None
    try:
        row = conn.execute(
            "SELECT access_token FROM accounts WHERE email = ?", (email,)
        ).fetchone()
    except sqlite3.Error as exc:
        raise ReadError(str(exc)) from None
    finally:
        conn.close()
    return (row[0] or "").strip() if row else ""


