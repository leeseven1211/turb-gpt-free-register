"""从真实回调的单调时钟事件计算并发和补位，业务自行按时结束。"""
from collections import Counter
from threading import Condition
from time import monotonic


def distribution(values):
    values = sorted(values)
    if not values:
        return {"n": 0, "mean": None, "p95": None, "max": None}
    return {"n": len(values), "mean": round(sum(values) / len(values), 4),
            "p95": round(values[int((len(values) - 1) * .95)], 4), "max": round(values[-1], 4)}


class SaturationMeter:
    def __init__(self, total, capacity=50):
        self.total, self.capacity = total, capacity
        self.condition = Condition()
        self.starts, self.ends, self.accounts = {}, {}, {}
        self.active_accounts = set()
        self.events, self.full, self.tail_samples = [], [], []
        self.errors = []
        self.started_during_tails = 0
        self.started_during_many_tails = 0
        self.peak = 0

    def start(self, run_id, account_id, tails):
        with self.condition:
            now = monotonic()
            if account_id in self.active_accounts or run_id in self.starts:
                self.errors.append("同账号重叠或执行重复进入")
            self.starts[run_id], self.accounts[run_id] = now, account_id
            self.active_accounts.add(account_id)
            count = len(self.starts) - len(self.ends)
            self.peak = max(self.peak, count)
            self.events.append((now, 1))
            self.started_during_tails += bool(tails)
            self.started_during_many_tails += tails >= 3
            if count == self.capacity:
                self.full.append((now, len(self.starts)))
            self.condition.notify_all()

    def end(self, run_id):
        with self.condition:
            self.ends[run_id] = monotonic()
            self.events.append((self.ends[run_id], -1))
            self.active_accounts.discard(self.accounts[run_id])
            self.condition.notify_all()

    def sample_tails(self, count, queued):
        with self.condition:
            self.tail_samples.append((monotonic(), count, queued))

    def snapshot(self):
        with self.condition:
            starts, ends = sorted(self.starts.values()), sorted(self.ends.values())
            observed = monotonic()
            if not starts:
                return {"started": 0, "completed": 0, "errors": list(self.errors)}
            left = starts[0] + 10
            right = starts[self.total - self.capacity] if len(starts) > self.total - self.capacity else observed
            right = max(left, right)
            changes = Counter()
            for run_id, begin in self.starts.items():
                end = self.ends.get(run_id, observed)
                if begin < right and end > left:
                    changes[max(left, begin)] += 1
                    changes[min(right, end)] -= 1
            active, area, previous = 0, 0.0, left
            for stamp, delta in sorted(changes.items()):
                area += active * (stamp - previous)
                active += delta
                previous = stamp
            replacements = [begin - done for begin, done in zip(starts[self.capacity:], ends)
                            if left <= done < right]
            groups = {int((ordinal - 1) // self.capacity) for stamp, ordinal in self.full
                      if left <= stamp < right and ordinal > self.capacity}
            return {
                "started": len(starts), "completed": len(ends), "capacity": self.capacity,
                "peak_business": self.peak, "steady_seconds": round(right - left, 3),
                "steady_mean_business": round(area / (right - left), 3) if right > left else 0,
                "restored_full_groups": sorted(groups), "refill_seconds": distribution(replacements),
                "initial_fill_seconds": round(starts[self.capacity - 1] - starts[0], 3)
                if len(starts) >= self.capacity else None,
                "started_while_other_accounts_settling": self.started_during_tails,
                "started_while_at_least_three_accounts_settling": self.started_during_many_tails,
                "max_parallel_tails": max((row[1] for row in self.tail_samples), default=0),
                "steady_queue_min": min((row[2] for row in self.tail_samples if left <= row[0] < right), default=0),
                "business_seconds": distribution([self.ends[key] - begin for key, begin in self.starts.items()
                                                   if key in self.ends]),
                "elapsed_seconds": round(observed - starts[0], 3), "errors": list(self.errors),
            }
