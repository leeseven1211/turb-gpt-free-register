"""静态识别绕过账号凭据仓储的写入；数据库另行维护运行时不变量。"""
from __future__ import annotations

import ast
import json
import re

PROTECTED = {
    'access_token', 'chatgpt_session', 'token_expires_at', 'token_expired',
    'token_revision', 'token_metadata_revision', 'token_verification_revision',
    'token_verification_state', 'token_verification_observation_id',
    'token_verification_checked_at', 'token_verification_http_status', 'token_last_observation_id',
    'token_verification_cause_code', 'token_verification_source',
}
PAYLOAD_POSITIONS = {
    'insert_row': 1, 'upsert_row_by': 2, 'insert_row_if_absent': 2,
    'patch_row': 2, 'patch_row_if_version': 2, 'claim_row': None,
    'claim_next_row': None, 'patch_rows_where': None,
    'patch_rows_where_returning': None, '_patch_account': 1,
}


def _name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ''


def _bindings(scope):
    bindings = {}
    for node in ast.walk(scope):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    bindings.setdefault(target.id, []).append(node.value)
                elif isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name):
                    bindings.setdefault(target.value.id, []).append(ast.Dict(keys=[target.slice], values=[node.value]))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value:
            bindings.setdefault(node.target.id, []).append(node.value)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == 'update' and isinstance(node.func.value, ast.Name) and node.args:
                bindings.setdefault(node.func.value.id, []).append(node.args[0])
    return bindings


def _keys(node, bindings, seen=frozenset()):
    if node is None:
        return set()
    if isinstance(node, ast.Dict):
        result = set()
        for key, value in zip(node.keys, node.values):
            if key is None:
                result |= _keys(value, bindings, seen)
            elif isinstance(key, ast.Constant) and isinstance(key.value, str):
                result.add(key.value)
                if key.value == 'data':
                    result |= _keys(value, bindings, seen)
        return result
    if isinstance(node, ast.Name) and node.id not in seen:
        return set().union(*(_keys(value, bindings, seen | {node.id}) for value in bindings.get(node.id, [])))
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        return {value.value for value in node.elts if isinstance(value, ast.Constant) and isinstance(value.value, str)}
    if isinstance(node, ast.Call) and _name(node.func) == 'dict':
        return {item.arg for item in node.keywords if item.arg} | set().union(*(_keys(arg, bindings, seen) for arg in node.args))
    if isinstance(node, ast.BinOp):
        return _keys(node.left, bindings, seen) | _keys(node.right, bindings, seen)
    if isinstance(node, ast.Call) and _name(node.func) == 'dumps' and node.args:
        return _keys(node.args[0], bindings, seen)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        try:
            value = json.loads(node.value)
        except ValueError:
            return set()
        if isinstance(value, dict):
            return set(value) | (set(value['data']) if isinstance(value.get('data'), dict) else set())
    return set()


def _account_table(node, bindings, seen=frozenset()):
    if isinstance(node, ast.Attribute) and node.attr == 'ACCOUNTS':
        return True
    if isinstance(node, ast.Constant) and node.value == 'registered_accounts':
        return True
    if isinstance(node, ast.Name) and node.id not in seen:
        return any(_account_table(value, bindings, seen | {node.id}) for value in bindings.get(node.id, []))
    return False


def violations(source: str) -> list[tuple[int, str]]:
    """返回明确写入受保护账号字段的位置，不读取或执行业务源码。"""
    tree = ast.parse(source)
    scopes = [tree, *(node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)))]
    failures = set()
    for scope in scopes:
        bindings = _bindings(scope)
        for node in ast.walk(scope):
            if not isinstance(node, ast.Call):
                continue
            name = _name(node.func)
            if name in PAYLOAD_POSITIONS:
                if name != '_patch_account' and not (node.args and _account_table(node.args[0], bindings)):
                    continue
                position = PAYLOAD_POSITIONS[name]
                payload = node.args[position] if position is not None and len(node.args) > position else None
                keys = _keys(payload, bindings)
                for item in node.keywords:
                    if item.arg in {'changes', 'payload', 'remove_data_keys'}:
                        keys |= _keys(item.value, bindings)
                for key in sorted(keys & PROTECTED):
                    failures.add((node.lineno, key))
            if name in {'execute', 'executemany'} and node.args:
                sql = ast.unparse(node.args[0])
                if not re.search(r'\b(?:UPDATE|INSERT\s+INTO)\b', sql, re.I):
                    continue
                if not re.search(r'\b(?:SET|INSERT\s+INTO)\b', sql, re.I):
                    continue
                if not ('registered_accounts' in sql or 'ACCOUNTS' in sql):
                    continue
                for key in PROTECTED:
                    if re.search(rf'\b{key}\b', sql):
                        failures.add((node.lineno, key))
    return sorted(failures)
