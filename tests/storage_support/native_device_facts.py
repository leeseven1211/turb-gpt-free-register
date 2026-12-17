"""原生程序 SQLite 交付夹具及设备回放校验，均使用合成数据。"""
import sqlite3
from pathlib import Path
from unittest import mock


def create_native_accounts(path):
    # pytest 临时目录中的原生交付库；不接业务 PostgreSQL。
    path = Path(path)
    if path.name != 'accounts.db':
        raise ValueError('原生夹具仅允许 accounts.db')
    with sqlite3.connect(path) as con:
        con.execute("CREATE TABLE accounts(id INTEGER,email TEXT,password TEXT,access_token TEXT,totp_secret TEXT,cookies TEXT,status TEXT)")
        con.execute("INSERT INTO accounts VALUES(1,'fixture@example.test','pw','at','','','registered')")


def write_native_executable(script, snapshot):
    script.write_text(
        "#!/usr/bin/env python3\nimport json,os,sys,sqlite3\n"
        "caps=['checkpoint','landing','session','bootstrap','plan_check','totp_checkpoint','core_checkpoint','plan_slot']\n"
        "print(json.dumps({'v':1,'type':'ready','data':{'v':1,'capabilities':caps}}),flush=True)\n"
        "sys.stdin.readline()\n"
        f"print(json.dumps({{'type':'device_snapshot','data':{snapshot!r}}}),flush=True)\n"
        "db=sys.argv[sys.argv.index('--db')+1]\n"
        "con=sqlite3.connect(db)\n"
        "con.execute('CREATE TABLE accounts(id INTEGER,email TEXT,password TEXT,access_token TEXT,totp_secret TEXT,cookies TEXT,status TEXT)')\n"
        "con.execute(\"INSERT INTO accounts VALUES(1,'fixture@example.test','pw','at','','','registered')\")\n"
        "con.commit()\n",
    )


def expected_replay(private):
    from core.storage.accounts import password_recovery
    return password_recovery._normalize_device_replay_provenance(
        private.get("_registration_replay"), required=True,
    )


def validate_private_session(private, session, snapshot, expected):
    from core.storage.accounts import device_snapshots, password_recovery
    owner = password_recovery._Owner(
        email="fixture@example.test", account_id=7, purpose="manual",
        operation_run_id=1, operation_execution_id="fixture-execution",
    )
    with mock.patch.object(device_snapshots, "load_registration_snapshot", return_value=snapshot), \
        mock.patch.object(device_snapshots, "list_snapshot_metadata", return_value=[
            {"id": snapshot["id"], "digest": snapshot["digest"]},
        ]):
        return password_recovery._validate_protocol_session(private, session, owner, expected)
