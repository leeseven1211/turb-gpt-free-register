"""存储边界诊断：只暴露位置、分类和不可逆语法指纹。"""
from __future__ import annotations

import ast
import copy
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    function: str
    rule: str
    fingerprint: str

    def key(self) -> tuple[str, str, str, str]:
        return self.path, self.function, self.rule, self.fingerprint


def fingerprint(value: ast.AST | str) -> str:
    # 复合语句只固定能力所在头部，内部已按各自语句单独计数；迁移一条查询不应改写未动的事务入口。
    if isinstance(value, ast.stmt) and hasattr(value, "body"):
        value = copy.copy(value)
        for field in ("body", "orelse", "finalbody", "handlers"):
            if hasattr(value, field):
                setattr(value, field, [])
    normalized = ast.dump(value, include_attributes=False) if isinstance(value, ast.AST) else value.strip()
    return hashlib.sha256(normalized.encode()).hexdigest()


def payload(findings: list[Finding]) -> dict:
    from collections import Counter
    counts = Counter(item.key() for item in findings)
    return {"version": 1, "entries": [
        dict(zip(("path", "function", "rule", "fingerprint"), key), count=count)
        for key, count in sorted(counts.items())
    ]}


def read_baseline(path: Path) -> dict[tuple, int]:
    data = json.loads(path.read_text())
    if data.get("version") != 1:
        raise ValueError("基线版本无效")
    result = {}
    for entry in data["entries"]:
        key = tuple(entry[name] for name in ("path", "function", "rule", "fingerprint"))
        count = entry["count"]
        if key in result or not isinstance(count, int) or isinstance(count, bool) or count < 1:
            raise ValueError("基线条目重复或次数无效")
        result[key] = count
    return result


def compare(findings: list[Finding], baseline: dict) -> tuple[list[Finding], set[tuple]]:
    from collections import Counter
    current = Counter(item.key() for item in findings)
    excess = {key for key, count in current.items() if count > baseline.get(key, 0)}
    stale = {key for key, count in baseline.items() if current.get(key, 0) < count}
    return [item for item in findings if item.key() in excess], stale


def diagnostic(finding: Finding) -> str:
    return json.dumps(asdict(finding), ensure_ascii=True, sort_keys=True)
