"""PostgreSQL兼容集合与离线截止时间的有限测试入口。"""
from contextlib import contextmanager
from core import db
from core.storage import postgres


def read_legacy_account_collection(path):
    return db._read_json(path, [])


def write_legacy_job_collection(path, payload):
    return db._write_json(path, payload)


@contextmanager
def deadline_checkout(*, deadline=None, inherited=False):
    target = None if inherited else 'postgresql://unit.invalid/test_deadline'
    with postgres.connect(target, deadline=deadline):
        yield
