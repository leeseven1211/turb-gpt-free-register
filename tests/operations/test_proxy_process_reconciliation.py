"""显式 root opt-in 的真实代理子进程清理验收；默认收集不接触数据库。"""
from __future__ import annotations
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if __name__ == '__main__' and str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if os.getenv('SETTLEMENT_DB_TESTS') == '1':
    from tests.operations.proxy_process_actors import _child_main
    from tests.operations.proxy_process_reconciliation_cases import ProxyProcessReconciliationCases
    from tests.operations.support_proxy_process import ProxyProcessFixture

    class ProxyProcessReconciliationPostgresTests(ProxyProcessReconciliationCases, ProxyProcessFixture):
        pass

if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] != '--child' or os.getenv('SETTLEMENT_DB_TESTS') != '1':
        raise SystemExit('child entry is reserved for root-opt-in isolated PostgreSQL acceptance')
    if str(ROOT) not in sys.path:
        raise SystemExit('root must launch this fixture with the repository in PYTHONPATH')
    _child_main(sys.argv[2], sys.argv[3])
