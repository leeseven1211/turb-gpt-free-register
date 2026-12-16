"""五十并发合成回归，测量结果保存在私有诊断目录。"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import platform
from unittest import skipUnless
from unittest.mock import patch

from tests.storage_support import projection_benchmark as bench
from tests.support_pg import PostgresTestCase


@skipUnless(os.getenv("TURB_RUN_PROJECTION_BENCHMARK") == "1", "按需运行固定工作量性能验收")
class ProjectionBenchmarkTests(PostgresTestCase):
    def test_fixed_workload_and_incremental_growth(self):
        self.enterContext(patch.dict(os.environ, {
            "OPERATION_TASK_DB_SCHEMA": self.schema, "TURB_DB_POOL_MAX": "50",
        }))
        report = dict(python=platform.python_version(), dependencies=bench.initialize(), rounds=[],
                      started_at=datetime.now(timezone.utc).isoformat(), cpu_count=os.cpu_count(),
                      load_average_start=os.getloadavg())
        path = Path("logs/run/diagnostics/20261216-projection-fix/benchmark-results.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        smoke = os.getenv("TURB_PROJECTION_BENCH_SMOKE") == "1"
        for groups in ((1,) if smoke else (1, 10)):
            jobs = bench.seed(2 if smoke else 50, name=f"bench-{groups}", groups=groups, emails=False)
            for mode in ("replay", "progress", "email", "mixed"):
                if mode == "progress":
                    bench.bind_emails(jobs)
                for repeat in range(1 if smoke else 3):
                    result = bench.run_round(jobs, mode=mode, repeat=repeat)
                    report["rounds"].append(dict(groups=groups, **result))
                    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        report["growth"] = bench.run_growth()
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        report["load_average_end"] = os.getloadavg()
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
