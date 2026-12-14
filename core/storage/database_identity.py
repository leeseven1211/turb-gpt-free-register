"""连接地址仅存储层注册，不透明身份可跨业务执行上下文传递。"""
from dataclasses import dataclass
import hashlib
import threading

_ADDRESSES: dict[str, str] = {}
_LOCK = threading.RLock()


@dataclass(frozen=True)
class DatabaseIdentity:
    key: str

    def __str__(self):
        return self.key


def capture_database(value):
    if isinstance(value, DatabaseIdentity):
        return value
    address = str(value or '')
    key = hashlib.sha256(address.encode()).hexdigest()
    with _LOCK:
        _ADDRESSES[key] = address
    return DatabaseIdentity(key)


def resolve_database(value):
    if isinstance(value, DatabaseIdentity):
        with _LOCK:
            if value.key not in _ADDRESSES:
                raise RuntimeError('数据库域身份不属于当前进程')
            return _ADDRESSES[value.key]
    return value
