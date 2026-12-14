"""共享业务预算的跨进程、原子认领、退出释放与恢复回归。"""
from __future__ import annotations




from tests.support_pg import PostgresTestCase




from tests.operations.execution_permits_global_and_type_cases import ExecutionPermitTestsPart1
from tests.operations.execution_permits_two_processes_share_cases import ExecutionPermitTestsPart2
from tests.operations.execution_permits_native_cancelled_future_cases import ExecutionPermitTestsPart3
from tests.operations.execution_permits_restart_registers_and_cases import ExecutionPermitTestsPart4
from tests.operations.execution_permits_sibling_completion_reconciles_cases import ExecutionPermitTestsPart5
from tests.operations.execution_permits_support import (
    _compete_for_last_slot,
)

class ExecutionPermitTests(ExecutionPermitTestsPart1, ExecutionPermitTestsPart2, ExecutionPermitTestsPart3, ExecutionPermitTestsPart4, ExecutionPermitTestsPart5, PostgresTestCase):
    pass
