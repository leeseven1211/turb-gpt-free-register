"""刷新协议配置退役的真实隔离库夹具、故障与多连接断言。"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from contextlib import contextmanager
from unittest.mock import patch

import psycopg
from cryptography.fernet import Fernet

from core.storage import postgres, runtime_config as store
from tests.storage_support.isolation import require_isolated
from tests.storage_support.orm_runtime import sql_mentions_relation

OLD_VALUES = {"OPENAI_PROTOCOL_VERSION": "v3", "ACCOUNT_TOKEN_REFRESH_DRIVER": "legacy",
              "ACCOUNT_AUTH_V2_ENABLED": "false"}
MARKER = {"retired": True, "operation": "refresh_at.protocol", "replacement": "protocol", "version": 1}
_SOURCE = "retire.refresh_at.protocol"


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":"), default=str).encode()).hexdigest()


def _raw_state():
    require_isolated()
    with postgres.connect() as conn:
        meta = conn.execute(f"SELECT active,revision FROM {postgres.qualified('runtime_config_meta')} WHERE id=1").fetchone()
        current = conn.execute(f"SELECT key,value_encrypted,updated_revision,updated_at FROM {postgres.qualified('runtime_config_values')} ORDER BY key").fetchall()
        history = conn.execute(f"SELECT revision,key,old_value_encrypted,new_value_encrypted,source,changed_at FROM {postgres.qualified('runtime_config_history')} ORDER BY revision,key").fetchall()
    return {"meta": tuple(meta), "current": [tuple(row) for row in current], "history": [tuple(row) for row in history]}


def _command(expected_revision, expected_values):
    require_isolated()
    from core.storage.runtime_config_retirement import retire_refresh_protocol_config

    try:
        return {"ok": True, "result": retire_refresh_protocol_config(
            expected_revision=expected_revision, expected_values=expected_values)}
    except store.RuntimeConfigStoreError as exc:
        return {"ok": False, "error_code": exc.code}


@contextmanager
def _fail_delete():
    """真实执行 DELETE 后注入失败，要求前面的历史新增和删除一起回滚。"""
    original = postgres.connect
    table = postgres.qualified("runtime_config_values")

    class FailDelete(psycopg.Cursor):
        def execute(self, query, *args, **kwargs):
            result = super().execute(query, *args, **kwargs)
            statement = str(query)
            if statement.lstrip().upper().startswith("DELETE") and sql_mentions_relation(statement, table):
                raise RuntimeError("synthetic_retirement_delete_failure")
            return result

    def connect(*args, **kwargs):
        kwargs.setdefault("cursor_factory", FailDelete)
        return original(*args, **kwargs)

    with patch.object(postgres, "connect", side_effect=connect):
        yield


class Trial:
    """密钥、原始密文及连接不离开支撑层，测试只消费有限断言事实。"""

    def __init__(self, *, old_values=None):
        require_isolated()
        self.__key = Fernet.generate_key().decode()
        self.__cipher = Fernet(self.__key.encode())
        self.__environment = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": self.__key})
        self.__environment.start()
        try:
            initial = dict(OLD_VALUES if old_values is None else old_values)
            store.write_values({**initial, "OTHER": "synthetic-unrelated-value"}, activate=True, source="test.seed")
            self.__before = _raw_state()
        except BaseException:
            self.__environment.stop()
            raise

    def close(self):
        self.__environment.stop()

    def retire(self, *, expected_revision=1, expected_values=None):
        return _command(expected_revision, dict(OLD_VALUES) if expected_values is None else expected_values)

    def state(self):
        current = _raw_state()
        previous = {row[0]: row for row in self.__before["current"]}
        existing = {row[0]: row for row in current["current"]}
        retired = [row for row in current["history"] if row[4] == _SOURCE]
        markers_valid = all(json.loads(self.__cipher.decrypt(row[3].encode()).decode()) == MARKER for row in retired)
        return {"revision": int(current["meta"][1]), "active": bool(current["meta"][0]),
                "current_keys": sorted(existing), "history_count": len(current["history"]),
                "history_revisions": [int(row[0]) for row in current["history"]],
                "retirement_keys": sorted(row[1] for row in retired),
                "history_old_cipher_preserved": all(row[2] == previous[row[1]][1] for row in retired),
                "retirement_markers_valid": markers_valid,
                "retirement_marker_ciphertext": all(row[3] != json.dumps(MARKER) for row in retired),
                "unrelated_unchanged": existing.get("OTHER") == previous.get("OTHER"),
                "original_history_unchanged": current["history"][:len(self.__before["history"])] == self.__before["history"],
                "all_rows_unchanged": current == self.__before,
                "raw_state_sha256": _digest(current)}

    def wrong_key(self):
        with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}):
            return self.retire()

    def corrupt_unrelated(self):
        require_isolated()
        with postgres.connect() as conn:
            conn.execute(f"UPDATE {postgres.qualified('runtime_config_values')} SET value_encrypted=%s WHERE key=%s",
                         ("synthetic-invalid-unrelated-cipher", "OTHER"))
        self.__before = _raw_state()

    def failure_after_delete(self):
        try:
            with _fail_delete():
                return self.retire()
        except RuntimeError as exc:
            return {"ok": False, "error_code": "synthetic_delete_failure" if str(exc) == "synthetic_retirement_delete_failure" else "unexpected_failure"}

    def ensure_no_initialization(self):
        with patch.object(store, "ensure_tables", side_effect=AssertionError("initialization_forbidden")):
            return self.retire()

    def facade_same_function(self):
        from core.storage.runtime_config_retirement import retire_refresh_protocol_config

        return store.retire_refresh_protocol_config is retire_refresh_protocol_config

    def contended_writer(self):
        """真实 writer 先持相同两把锁；退役等待其提交后须拒绝旧 revision。"""
        held, release, done = threading.Event(), threading.Event(), threading.Event()
        holder_pid, errors, outcome = [], [], {}

        def writer():
            try:
                require_isolated()
                with store.transaction() as conn:
                    holder_pid.append(conn.execute("SELECT pg_backend_pid()").fetchone()[0])
                    store.write_values({"OPENAI_PROTOCOL_VERSION": "v2"}, conn=conn, source="test.competing")
                    held.set()
                    if not release.wait(6):
                        raise TimeoutError("writer_timeout")
            except BaseException as exc:
                errors.append(type(exc).__name__)
                held.set()

        def retire():
            try:
                outcome.update(self.retire())
            except BaseException as exc:
                errors.append(type(exc).__name__)
            finally:
                done.set()

        first, second = threading.Thread(target=writer), threading.Thread(target=retire)
        first.start()
        waiting = False
        try:
            if not held.wait(6) or not holder_pid:
                raise AssertionError("writer_not_ready")
            second.start()
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                require_isolated()
                with postgres.connect() as conn:
                    waiting = bool(conn.execute("""SELECT EXISTS (
                        SELECT 1 FROM pg_locks h JOIN pg_locks w ON h.locktype=w.locktype
                        AND h.database IS NOT DISTINCT FROM w.database AND h.classid=w.classid
                        AND h.objid=w.objid AND h.objsubid=w.objsubid AND h.pid<>w.pid
                        WHERE h.locktype='advisory' AND h.pid=%s AND h.granted AND NOT w.granted)""",
                        (holder_pid[0],)).fetchone()[0])
                if waiting:
                    break
                time.sleep(.02)
            blocked = waiting and not done.is_set()
        finally:
            release.set()
            first.join(8)
            if second.ident is not None:
                second.join(8)
        if errors or first.is_alive() or second.is_alive():
            raise AssertionError("concurrent_worker_failed")
        return {"waiter_observed": waiting, "second_blocked": blocked, "retirement": outcome,
                "revision": self.state()["revision"], "retirement_history_count": len(self.state()["retirement_keys"])}
