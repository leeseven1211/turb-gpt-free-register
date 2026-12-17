"""派发前读取容量提示，避免满额时对每个候选反复执行准入事务。"""
from config.concurrency import POLICY_KEYS
from core.operations.concurrency_policy import normalize_policy_snapshot, resolve_admission_class
from core.storage.operations import admission_work


class DispatchBudget:
    def __init__(self, values, counts):
        self.values = values
        self.counts = dict(counts)

    @classmethod
    def read(cls):
        (values, revision, migration), (counts, active) = admission_work.dispatch_snapshot(
            POLICY_KEYS, normalize=normalize_policy_snapshot,
        )
        return cls(None if migration else values, counts)

    def available(self, run):
        if self.values is None:
            return True
        spec = resolve_admission_class(run)
        return (self.counts.get(("global", "deployment"), 0) < self.values["GLOBAL_TASK_WORKERS"]
                and self.counts.get(("type", spec.key), 0) < self.values[spec.config_key])

    def admitted(self, execution):
        # 本轮成功分配计入提示；并行释放导致的保守估计在下轮重新读取。
        for scope in execution.admission_scopes:
            key = scope["kind"], scope["key"]
            self.counts[key] = self.counts.get(key, 0) + int(scope.get("units", 1))
