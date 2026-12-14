"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from core.storage.records import ACCOUNTS, JOBS
from tests.storage_support.isolation import require_isolated


def setUp_init_1():
    require_isolated()
    return rs.init()


def setUp_insert_row_2(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def setUp_init_3():
    require_isolated()
    return rs.init()


def setUp_insert_row_4(payload):
    require_isolated()
    return rs.insert_row(JOBS, payload)


def setUp_insert_row_5(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)
