"""只合并原候选序中相邻的同批受管任务，退出时收口未提交执行器的许可。"""
from core.operations.concurrency_policy import resolve_admission_class
from core.operations.managed_admission_candidates import _wide_run
from core.operations.managed_admission_contracts import COMPAT_LIMIT, GROUP_LIMIT


class ManagedDispatchClaims:
    def __init__(self, runs, handlers, capacity_handlers, budget):
        self.runs, self.handlers, self.capacity_handlers, self.budget = runs, handlers, capacity_handlers, budget
        self.pending = {}

    def contains(self, run):
        return int(run["id"]) in self.pending

    def _eligible(self, run):
        kind = str(run.get("task_type") or "")
        entry = self.handlers.get(kind)
        if (not entry or self.capacity_handlers.get(kind) is not None or not run.get("batch_id")
                or not (run.get("data") or {}).get("bulk_target_round_id")):
            return False
        sources = entry[1]
        return sources is None or str(run.get("source_system") or "") in sources

    def _limit(self, first, available):
        limit = min(GROUP_LIMIT if _wide_run(first) is not None else COMPAT_LIMIT, available)
        if self.budget is not None and self.budget.values is not None:
            spec = resolve_admission_class(first)
            for kind, key, setting in (("global", "deployment", "GLOBAL_TASK_WORKERS"),
                                       ("type", spec.key, spec.config_key)):
                limit = min(limit, self.budget.values[setting] - self.budget.counts.get((kind, key), 0))
        return max(1, limit)

    def claim(self, position, available):
        from core.operations import operation_run_dispatcher as dispatcher, task_gateway as gateway

        first = self.runs[position]
        cached = self.pending.pop(int(first["id"]), None)
        if cached is not None:
            return cached
        kind = str(first.get("task_type") or "")
        if not self._eligible(first):
            return gateway.admit_operation_run(first, self.capacity_handlers.get(kind))
        group = [first]
        wide = _wide_run(first)
        seen = [{identity} for identity in wide[1]] if wide is not None else None
        for candidate in self.runs[position + 1:position + self._limit(first, available)]:
            if (candidate.get("batch_id") != first.get("batch_id")
                    or candidate.get("task_type") != first.get("task_type") or not self._eligible(candidate)):
                break
            if wide is not None:
                current = _wide_run(candidate)
                if (current is None or current[0] != wide[0]
                        or any(identity in present for identity, present in zip(current[1], seen))):
                    break
            if not dispatcher.reserve_dispatch(int(candidate["id"])):
                break
            group.append(candidate)
            if wide is not None:
                for identity, present in zip(current[1], seen):
                    present.add(identity)
        if len(group) == 1:
            return gateway.admit_operation_run(first, self.capacity_handlers.get(kind))
        try:
            results = gateway.admit_operation_runs(group)
        except BaseException:
            # 未知提交或责任登记错误保留数据库许可，绝不在此猜测补偿。
            for candidate in group[1:]:
                dispatcher._forget_dispatch(int(candidate["id"]))
            raise
        for candidate, result in zip(group[1:], results[1:]):
            self.pending[int(candidate["id"])] = result
        return results[0]

    def discard(self, run):
        from core.operations import operation_run_dispatcher as dispatcher, task_gateway as gateway

        result = self.pending.pop(int(run["id"]), None)
        try:
            if result is not None and result.admitted:
                try:
                    gateway.rollback_admission(result.context, reason="batch_dispatch_not_submitted")
                except Exception:
                    from core.operations import managed_admission_recovery as recovery
                    recovery.retain_contexts([result.context])
        finally:
            dispatcher._forget_dispatch(int(run["id"]))

    def close(self):
        for run in self.runs:
            if self.contains(run):
                self.discard(run)
