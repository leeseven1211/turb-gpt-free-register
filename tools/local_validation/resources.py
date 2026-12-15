"""只按明确验证过的测试范围分级，无法判定时独占。"""
from collections.abc import Sequence
from pathlib import Path


LEVELS = ("offline", "normal", "heavy", "exclusive")
_FILES = {
    "tests/storage_support/test_isolation.py": "offline",
    "tests/tools/test_test_profiles.py": "offline",
    "tests/storage/test_orm_transactions.py": "heavy",
    "tests/storage/test_email_inventory_indexes.py": "exclusive",
    "tests/operations/test_settlement_recovery_postgres.py": "exclusive",
}


def _level(target: str) -> str:
    file, _, node = target.partition("::")
    path = Path(file).as_posix()
    if path == "tests/storage/test_record_store.py" and node.split("::")[0] in {
        "QueryTests", "PartialUpdateTests",
    }:
        return "normal"
    return _FILES.get(path, "exclusive")


def classify_targets(args: Sequence[str]) -> str:
    targets = []
    values = iter(args)
    for index, value in enumerate(values):
        if value == "--" and index == 0:
            continue
        if value in {"-q", "-v", "-vv", "-x", "-s", "--disable-warnings"}:
            continue
        if value in {"-k", "--tb", "--maxfail"}:
            if next(values, None) is None:
                return "exclusive"
            continue
        if value.startswith(("--tb=", "--maxfail=")):
            continue
        if value.startswith("-"):
            return "exclusive"
        targets.append(_level(value))
    return max(targets, key=LEVELS.index, default="exclusive")
