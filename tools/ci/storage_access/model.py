"""存储边界诊断；不保留历史宽限或代码原文。"""
from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
import hashlib
import json


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    function: str
    rule: str
    fingerprint: str


def canonical_ast(value):
    """保存节点类型、全部语义字段和常量类型，不依赖解释器的ast.dump默认格式。"""
    if isinstance(value, ast.AST):
        fields = dict(ast.iter_fields(value))
        # Python 3.12增加泛型参数，3.13增加类型参数默认值；旧版的“无参数/无默认”同义。
        if type(value).__name__ in {"FunctionDef", "AsyncFunctionDef", "ClassDef"}:
            fields.setdefault("type_params", [])
        if type(value).__name__ in {"TypeVar", "ParamSpec", "TypeVarTuple"}:
            fields.setdefault("default_value", None)
        if isinstance(value, ast.Constant):
            fields.setdefault("kind", None)
        return [type(value).__name__, [[name, canonical_ast(item)] for name, item in sorted(fields.items())]]
    if isinstance(value, list):
        return ["list", [canonical_ast(item) for item in value]]
    if isinstance(value, tuple):
        return ["tuple", [canonical_ast(item) for item in value]]
    if isinstance(value, bytes):
        return ["bytes", value.hex()]
    if isinstance(value, float):
        return ["float", value.hex()]
    if isinstance(value, complex):
        return ["complex", value.real.hex(), value.imag.hex()]
    if value is Ellipsis:
        return ["ellipsis"]
    if value is None or type(value) in {str, int, bool}:
        return [type(value).__name__, value]
    raise TypeError(f"不支持的AST字段类型：{type(value).__name__}")


def fingerprint(value: ast.AST | str) -> str:
    normalized = (json.dumps(canonical_ast(value), ensure_ascii=True, separators=(",", ":"))
                  if isinstance(value, ast.AST) else value.strip())
    return hashlib.sha256(normalized.encode()).hexdigest()


def diagnostic(finding: Finding) -> str:
    return json.dumps(asdict(finding), ensure_ascii=True, sort_keys=True)
