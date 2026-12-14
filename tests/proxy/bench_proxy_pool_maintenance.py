"""隔离库合成代理维护基准，显式运行，不接触业务资源或供应商。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import statistics
import threading
import time
from unittest.mock import patch


from core.proxy import pool as proxy_pool
from core.storage.proxy import pool as store
from tests.support_pg import PostgresTestCase


from tests.storage_support import proxy_record_facts

from tests.storage_support import proxy_benchmark, proxy_transactions

class ProxyMaintenanceBenchmark(PostgresTestCase):
    def test_synthetic_500_active_and_40000_terminal(self):
        proxy_transactions.initialize_records()
        now, old, expires = store._stamp(), store._stamp(-600), store._stamp(3600)
        history_old = store._stamp(-8 * 24 * 60 * 60)
        plan = proxy_benchmark.prepare_maintenance_dataset(now, old, expires, history_old)


        def scans(node):
            rows = [{key: node[key] for key in ("Node Type", "Index Name", "Actual Rows", "Rows Removed by Filter")
                     if key in node}] if "Scan" in node["Node Type"] else []
            return rows + [item for child in node.get("Plans", []) for item in scans(child)]

        print("历史清理执行计划 " + json.dumps({"execution_ms": plan["Execution Time"],
                                             "scans": scans(plan["Plan"])}, ensure_ascii=False))
        policy = {"max_age": 3600, "max_idle": 300, "min_ready": 91, "min_ttl": 300,
                  "max_size": 500, "workers": 20}
        for workers in (2, 10, 20):
            metrics = {"workers": workers, "sql": 0, "maintenance_sql": 0, "maintenance_calls": 0,
                       "connection_wait_ms": [], "capacity_wait_ms": [], "capacity_hold_ms": []}
            metrics_lock = threading.Lock()
            tx_state = threading.local()

            original_maintenance = store.maintenance

            def maintenance(**kwargs):
                with metrics_lock:
                    metrics["maintenance_calls"] += 1
                return original_maintenance(**dict(kwargs, warm_profiles={"bench"}))

            barrier = threading.Barrier(workers)

            def run(_):
                tx_state.maintenance_worker = True
                barrier.wait(timeout=5)
                return proxy_pool.maintain_once(role="check")

            probes = []
            with patch.object(proxy_pool, "settings", return_value=policy), \
                 patch.object(proxy_pool, "_profiles", {}), patch.object(proxy_pool, "_prewarm", False), \
                 patch.object(proxy_pool, "_current_profile_keys", return_value=set()), \
                 patch.object(store, "maintenance", side_effect=maintenance), \
                 proxy_benchmark.instrument_maintenance(metrics, metrics_lock, tx_state), \
                 ThreadPoolExecutor(max_workers=workers) as executor:
                started = time.perf_counter()
                futures = [executor.submit(run, index) for index in range(workers)]
                while not all(future.done() for future in futures):
                    probe = time.perf_counter()
                    proxy_benchmark.probe_ready_read()
                    probes.append((time.perf_counter() - probe) * 1000)
                    if len(probes) < 200:
                        threading.Event().wait(0.005)
                for future in futures:
                    future.result(timeout=30)
                metrics["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 2)
            for key in ("connection_wait_ms", "capacity_wait_ms", "capacity_hold_ms"):
                values = metrics[key]
                metrics[key] = {"count": len(values), "total": round(sum(values), 2),
                                "max": round(max(values, default=0), 2)}
            metrics["ordinary_read_ms"] = {"count": len(probes), "median": round(statistics.median(probes), 2) if probes else 0,
                                             "max": round(max(probes, default=0), 2)}
            print("代理维护基准 " + json.dumps(metrics, ensure_ascii=False))
        self.assertEqual(store.counts(), {"cooldown": 409, "ready": 91,
                                         "failed": 13333, "retired": 13334, "expired": 13333})
        # 再确认到期历史真正返回候选时仍只扫描有界数量，不以空结果计划代替清理负载。
        plan = proxy_benchmark.expire_terminal_history(history_old, store._stamp(-7 * 24 * 60 * 60))
        print("到期历史执行计划 " + json.dumps({"execution_ms": plan["Execution Time"],
                                             "scans": scans(plan["Plan"])}, ensure_ascii=False))
        started = time.perf_counter()
        retired = store.maintenance(max_age=3600, max_idle=300, min_ready=91, min_ttl=300,
                                    max_size=500, warm_profiles={"bench"})
        self.assertEqual(retired, [])
        self.assertEqual(proxy_record_facts.count_proxy_pool_resources(), 40300)
        print("到期历史清理 " + json.dumps({"elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                                          "removed": 200}, ensure_ascii=False))
