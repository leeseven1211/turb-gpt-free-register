"""测试共用替身与夹具；保留原隔离和断言语义。"""
from __future__ import annotations
import psycopg
from core.operations import permit_lifecycle


class _UnknownSqlstate(psycopg.DatabaseError):
    sqlstate = "ZZ999"


class _Admission:
    def __init__(self):
        self.blocked = set()

    def block(self, reason):
        self.blocked.add(reason)

    def unblock(self, reason):
        self.blocked.discard(reason)

    def reasons(self):
        return tuple(self.blocked)


class _Clock:
    def __init__(self):
        self.value = 1000.0

    def monotonic(self):
        return self.value


_ORIGINAL_RELEASE_PERMIT = permit_lifecycle.release_permit
