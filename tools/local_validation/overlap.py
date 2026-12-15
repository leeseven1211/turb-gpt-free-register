"""只读比较本地计时回执。候选从不决定测试是否执行。"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re

from tools.local_validation.timing import RunSummary
from tools.test_profiles import PROFILES


@dataclass(frozen=True)
class Candidate:
    previous: str
    current: str
    reason: str


def _interval(item: RunSummary) -> bool:
    return (
        type(item.started_ms) is int and type(item.ended_ms) is int
        and 0 <= item.started_ms <= item.ended_ms
    )


def _comparable(item: RunSummary) -> bool:
    return bool(
        _interval(item) and item.revision and item.dirty is False and item.scopes and item.filters
        and (item.status, item.exit_code) in {("completed", 0), ("pytest_error", 1)}
    )


def _overlap(left: RunSummary, right: RunSummary) -> bool:
    return any(a[:len(b)] == b or b[:len(a)] == a for a in left.scopes for b in right.scopes)


def find_candidates(records: Sequence[RunSummary]) -> list[Candidate]:
    """每次启动最多匹配一条，优先找相同有序范围，再找最近的部分交集。"""
    candidates = []
    groups = {}
    unique = {r.run_id: r for r in records if _comparable(r)}
    for current in sorted(unique.values(), key=lambda r: (r.started_ms, r.run_id)):
        group = groups.setdefault((current.revision, current.profile, current.filters), [])
        match = next((r for r in reversed(group) if r.scopes == current.scopes), None)
        if match is None:
            match = next((r for r in reversed(group) if _overlap(r, current)), None)
            reason = "scope_overlap"
        elif match.ended_ms > current.started_ms:
            reason = "concurrent"
        elif match.exit_code:
            reason = "retry"
        else:
            reason = "green_then_red" if current.exit_code else "repeat"
        if match:
            candidates.append(Candidate(match.run_id, current.run_id, reason))
        group.append(current)
    return candidates


def _concurrency_ms(items: Sequence[RunSummary]) -> int:
    """所有具备时间区间的入口中，同时运行两个及以上的时间并集。"""
    events = Counter()
    for item in items:
        if _interval(item):
            events[item.started_ms] += 1
            events[item.ended_ms] -= 1
    active = previous = total = 0
    for at in sorted(events):
        if active >= 2:
            total += at - previous
        active += events[at]
        previous = at
    return total


def aggregate(records: Sequence[RunSummary]) -> dict:
    items = list({r.run_id: r for r in records}.values())
    hits = find_candidates(items)
    return {
        "starts": len(items),
        "unknown": sum(not _comparable(r) for r in items),
        "timed": sum(_interval(r) for r in items),
        "concurrent_ms": _concurrency_ms(items),
        "blocking_ms": None,
        "counts": dict(Counter(hit.reason for hit in hits)),
        "candidates": [asdict(hit) for hit in hits],
    }


def _digest(value) -> bool:
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{64}", value))


def _read(path: Path) -> RunSummary | None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError
    if data.get("pytest_process_ms") is None:
        return None
    if not (
        re.fullmatch("[0-9a-f]{32}", data["run_id"]) and data["profile"] in PROFILES
        and isinstance(data["status"], str) and type(data["exit_code"]) is int
    ):
        raise ValueError
    scopes = data.get("scopes", [])
    if not isinstance(scopes, list) or not all(
        isinstance(parts, list) and parts and all(map(_digest, parts)) for parts in scopes
    ):
        raise ValueError
    revision = data.get("revision")
    filters = data.get("filters")
    return RunSummary(
        data["run_id"], data["profile"], data["status"], data["exit_code"],
        data.get("started_ms"), data.get("ended_ms"),
        revision if revision and re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}", revision) else None,
        data.get("dirty"), tuple(map(tuple, scopes)), filters if _digest(filters) else None,
    )


def read_report(directories: Sequence[Path]) -> dict:
    items = []
    invalid = 0
    for directory in dict.fromkeys(directories):
        if not directory.is_dir():
            raise ValueError("请指定存在的本地计时回执目录")
        for path in directory.glob("*.json"):
            try:
                if path.is_symlink() or not path.is_file() or path.stat().st_size > 1_048_576:
                    raise ValueError
                item = _read(path)
            except (OSError, TypeError, ValueError, KeyError, RecursionError):
                invalid += 1
                continue
            if item is not None:
                items.append(item)
    return dict(aggregate(items), invalid=invalid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="*", type=Path, help="各工作树的计时回执目录")
    args = parser.parse_args()
    try:
        report = read_report(args.directories or [Path("logs/run/diagnostics/validation")])
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
