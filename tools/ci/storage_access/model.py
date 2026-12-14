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


def fingerprint(value: ast.AST | str) -> str:
    normalized = ast.dump(value, include_attributes=False) if isinstance(value, ast.AST) else value.strip()
    return hashlib.sha256(normalized.encode()).hexdigest()


def diagnostic(finding: Finding) -> str:
    return json.dumps(asdict(finding), ensure_ascii=True, sort_keys=True)
