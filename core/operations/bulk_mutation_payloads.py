"""批量命令的载荷校验、哈希与已提交回执的脱敏投影。"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Iterable, Mapping
from typing import Any

from .contracts import BulkItemResult, BulkMutationResult


_SECRET_PARTS = ('password', 'secret', 'token', 'cookie', 'otp', 'authorization', 'session', 'credential')
_SECRET_VALUE = re.compile(r'(?i)(?:\bbearer\s+\S+|\bsk-[a-z0-9_-]{16,}|\beyJ[a-z0-9_-]{12,}\.[a-z0-9_-]+\.[a-z0-9_-]+|-----BEGIN .*PRIVATE KEY-----)')


def _operation_name(operation: str) -> str:
    if not isinstance(operation, str) or not operation.strip() or len(operation) > 120:
        raise ValueError('invalid_bulk_operation')
    return operation.strip()


def _sensitive_name(key: str) -> bool:
    text = key.lower()
    return text == 'key' or text.endswith('_key') or any(part in text for part in _SECRET_PARTS)


def _json_value(value: Any, *, depth: int = 0, business_text: bool = False) -> Any:
    """只接受完整的非敏感 JSON 值；不把对象转字符串，也不截断集合。"""
    if depth > 12:
        raise ValueError('bulk_payload_too_deep')
    if value is None or type(value) in (bool, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError('bulk_payload_not_finite')
        return value
    if isinstance(value, str):
        if not business_text and (_SECRET_VALUE.search(value) or re.search(r'https?://[^/@\s]+:[^/@\s]+@',value,re.I)):
            raise ValueError('bulk_sensitive_value')
        return value
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError('bulk_payload_key_must_be_string')
            if _sensitive_name(key):
                raise ValueError('bulk_sensitive_field')
            result[key] = _json_value(item, depth=depth + 1, business_text=business_text)
        return result
    if isinstance(value, (list, tuple)):
        return [_json_value(item, depth=depth + 1, business_text=business_text) for item in value]
    raise TypeError('bulk_payload_must_be_json')


def _digest(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def _chunk_items(chunk: tuple, raw: Any) -> list[dict]:
    """只有 handler 明确确认的目标才成功；漏报目标返回稳定失败原因。"""
    if isinstance(raw, BulkMutationResult):
        values = raw.items
    elif isinstance(raw, BulkItemResult):
        values = [raw]
    elif isinstance(raw, Mapping):
        values = []
        for key, value in raw.items():
            if isinstance(value, BulkItemResult):
                values.append(value)
            elif isinstance(value, Mapping):
                values.append({**value,'key':value.get('key',key)})
            else:
                values.append({'key':key,'status':value})
    elif isinstance(raw, Iterable) and not isinstance(raw, (str, bytes)):
        values = raw
    else:
        values = ()
    by_key = {}
    for value in values:
        if isinstance(value, BulkItemResult):
            item = value
        elif isinstance(value, Mapping):
            item = BulkItemResult(key=value.get('key'),status=value.get('status'),
                reason_code=value.get('reason_code'),reason=value.get('reason') or '',data=value.get('data'))
        else:
            continue
        if item.key in chunk:
            by_key[item.key] = item
    result = []
    for target in chunk:
        item = by_key.get(target, BulkItemResult(target,'failed',
            'bulk_result_missing','handler 未返回目标回执'))
        # key 是逐项目契约的目标身份，不是可携带凭据的任意参数字段。
        result.append({
            'key': _json_value(item.key),
            'status': item.status,
            'reason_code': _receipt_value(item.reason_code),
            'reason': _receipt_value(item.reason),
            'data': _receipt_value(item.data),
        })
    return result


def _receipt_value(value: Any) -> Any:
    """脱敏诊断文本及任意回执字段，但完整保留合法集合。"""
    from core.storage.operations import common
    if isinstance(value, str):
        # 私钥整体先替换，不能只删 BEGIN 标头留下正文。
        value = re.sub(r'-----BEGIN [^\r\n]*PRIVATE KEY-----.*?(?:-----END [^\r\n]*PRIVATE KEY-----|$)',
            '[REDACTED_CREDENTIAL]',value,flags=re.I|re.S)
        value = _SECRET_VALUE.sub('[REDACTED_CREDENTIAL]',value)
        return common._PROXY_RE.sub(r'\g<scheme>***@',
            common._JWT_RE.sub('[REDACTED_TOKEN]',value))
    if isinstance(value, Mapping):
        return {key:_receipt_value(item) for key,item in value.items()
            if isinstance(key,str) and not _sensitive_name(key)}
    if isinstance(value,(list,tuple)):
        return [_receipt_value(item) for item in value]
    return _json_value(value)
