"""有限退役刷新 AT 协议旧配置；归档原密文，不把退役标记作为当前配置。"""
from __future__ import annotations

import json

from core.storage.orm import runtime_config as config_entities
from core.storage.orm import runtime_config_retirement as retirement_entities

_RETIRED_KEYS = frozenset({"OPENAI_PROTOCOL_VERSION", "ACCOUNT_TOKEN_REFRESH_DRIVER", "ACCOUNT_AUTH_V2_ENABLED"})
_SOURCE = "retire.refresh_at.protocol"
_MARKER = json.dumps({"retired": True, "operation": "refresh_at.protocol", "replacement": "protocol", "version": 1},
                     sort_keys=True, separators=(",", ":"))


def retire_refresh_protocol_config(*, expected_revision: int, expected_values: dict[str, str]) -> dict:
    """按版本及旧键原值 CAS 退役；无键且期望一致时不增版本或历史。"""
    # 延迟导入保证 runtime_config 的同一函数重导出不会形成初始化循环。
    from core.storage import runtime_config as store

    if (type(expected_revision) is not int or expected_revision < 0
            or not isinstance(expected_values, dict)
            or any(key not in _RETIRED_KEYS or not isinstance(value, str) for key, value in expected_values.items())):
        raise store.RuntimeConfigStoreError("invalid_retirement_expectation")
    expected = dict(expected_values)
    with store.transaction() as connection:
        metadata = config_entities.metadata(connection, for_update=True)
        if metadata is None:
            raise store.RuntimeConfigStoreError("configuration_not_initialized")
        revision = int(metadata["revision"])
        if revision != expected_revision:
            raise store.RuntimeConfigStoreError("revision_conflict")
        encrypted = retirement_entities.locked_values(connection, sorted(_RETIRED_KEYS))
        if not encrypted:
            if expected:
                raise store.RuntimeConfigStoreError("values_conflict")
            return {"changed": False, "retired_keys": [], "previous_revision": revision, "revision": revision}
        cipher = store._cipher()
        current = {key: store._decrypt(cipher, value) for key, value in encrypted.items()}
        if current != expected:
            raise store.RuntimeConfigStoreError("values_conflict")
        next_revision = revision + 1
        payload = [{"key": key, "old_value_encrypted": encrypted[key],
                    "new_value_encrypted": store._encrypt(cipher, _MARKER)} for key in sorted(encrypted)]
        retirement_entities.retire(connection, payload, next_revision, _SOURCE)
    return {"changed": True, "retired_keys": sorted(encrypted),
            "previous_revision": revision, "revision": next_revision}
