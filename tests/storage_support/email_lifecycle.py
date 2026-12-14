"""邮箱测试固定建表生命周期，不向调用方暴露表或连接。"""
from core.storage import records, registration
from tests.storage_support.isolation import require_isolated


def initialize_records():
    require_isolated()
    records.init()


def reset_records():
    records.reset_ready()


def initialize_registration():
    require_isolated()
    registration.init()


def reset_registration():
    registration.reset_ready()
