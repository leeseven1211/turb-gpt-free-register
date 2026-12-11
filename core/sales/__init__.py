"""账号贩卖区核心模块。"""
from importlib import import_module

__all__ = ["store"]


def __getattr__(name: str):
    if name == "store":
        return import_module(".store", __name__)
    raise AttributeError(name)
