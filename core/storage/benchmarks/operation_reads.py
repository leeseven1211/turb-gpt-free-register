"""任务读取基准的隔离账号和统计信息。"""
from core.storage import records
from core.storage.operations import store

from .isolation import require_isolated


def seed_accounts():
    require_isolated()
    with records.transaction() as conn:
        ids = [records.insert_row(records.ACCOUNTS, {"email": f"read-benchmark-{n}@example.test"}, conn=conn) for n in range(1000)]
    return ids


def analyze():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute("ANALYZE " + store._table("operation_tasks"))
        cur.execute("ANALYZE " + store._table("operation_runs"))


def initialize_comparison(compare_ref, repository):
    """旧读取模块仅在隔离数据层加载；工具只取得限定任务列表读取器。"""
    import subprocess
    import sys
    import types
    from pathlib import Path
    from core.storage.benchmarks.performance import initialize_task_center
    from .isolation import require_isolated
    require_isolated()
    initialize_task_center()
    old = types.ModuleType("benchmark_original_operation_store")
    old.__file__ = str(Path(repository) / "core/storage/operations/store.py")
    sys.modules[old.__name__] = old
    source = subprocess.check_output(["git", "show", compare_ref + ":core/storage/operations/store.py"],
                                     cwd=repository, text=True)
    exec(compile(source, old.__file__, "exec"), old.__dict__)
    old.init()
    return TaskReader(old.list_tasks)


class TaskReader:
    """只提供原任务列表领域读方法，不返回旧模块或连接。"""
    def __init__(self, read_tasks):
        self.__read_tasks = read_tasks

    def list_tasks(self, *, page_size, include_facets, status=""):
        options = {"page_size": page_size, "include_facets": include_facets}
        if status:
            options["status"] = status
        return self.__read_tasks(**options)
