"""Rust 桥接的本地交付数据库与合成进程夹具；不访问业务库。"""

from pathlib import Path
import stat

_FAKE = """#!/usr/bin/env python3
import os
import sqlite3
import sys
import time

args = sys.argv[1:]
if args and args[0] == "--version":
    print("sentinel-rs 0.1.0")
    raise SystemExit(0)

db = args[args.index("--db") + 1]
pool = os.environ["REG_MAIL_EMAIL_FILE"]
line = open(pool, encoding="utf-8").read().strip()
email, code_url = line.split("----", 1)
assert code_url.startswith("http://"), code_url
for marker in ("[1/10] warmup", "[5/10] 密码注册成功", "[7/10] OTP 验证成功"):
    print(marker, flush=True)
status = os.environ.get("FAKE_STATUS", "registered")
token = "" if os.environ.get("FAKE_NO_TOKEN") == "1" else "header.payload.signature"
con = sqlite3.connect(db)
con.execute(
    "CREATE TABLE IF NOT EXISTS accounts (id INTEGER PRIMARY KEY AUTOINCREMENT,"
    " email TEXT UNIQUE, password TEXT, access_token TEXT, totp_secret TEXT,"
    " cookies TEXT, status TEXT, created_at INTEGER DEFAULT 0, updated_at INTEGER DEFAULT 0)"
)
con.execute(
    "INSERT OR REPLACE INTO accounts(email,password,access_token,totp_secret,cookies,status)"
    " VALUES(?,?,?,?,?,?)",
    (email, "secret-password", token, "", "a=b; c=d", status),
)
con.commit()
con.close()
print("注册完成", flush=True)
"""


def _write_binary(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "sentinel-rs"
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def pending_database(path: Path, *, email: str = "fixture@example.test", password: str = "pending-pass") -> Path:
    import sqlite3

    con = sqlite3.connect(path)
    con.execute(
        "CREATE TABLE accounts (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE,"
        " password TEXT, access_token TEXT, totp_secret TEXT, cookies TEXT, status TEXT,"
        " created_at INTEGER DEFAULT 0, updated_at INTEGER DEFAULT 0)"
    )
    con.execute(
        "INSERT INTO accounts(email,password,access_token,totp_secret,cookies,status) VALUES(?,?,?,?,?,?)",
        (email, password, "", "", "", "pending_otp"),
    )
    con.commit()
    con.close()
    return path


def failing_binary(tmp_path):
    body = (
        _FAKE.split("status = os.environ", 1)[0]
        + "\nprint('失败 password=topsecret token=abc123', flush=True)\nraise SystemExit(3)\n"
    )
    return _write_binary(tmp_path, body)


def binary(tmp_path):
    return _write_binary(tmp_path, _FAKE)
