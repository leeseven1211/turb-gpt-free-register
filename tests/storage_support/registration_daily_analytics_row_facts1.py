"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def setUp_init_1():
    require_isolated()
    return rs.init()
