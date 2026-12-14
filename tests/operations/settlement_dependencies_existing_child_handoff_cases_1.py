"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from core.operations.settlement_contracts import seal_intent, thaw
from tests.operations.settlement_dependencies_support import (
    existing_child_obligation,
)


class SettlementDependencyShapeTestsPart1:
    def test_existing_child_handoff_freezes_original_parent_generation(self):
        parent = {"id": 1, "source_system": "webui_runtime", "run": {"id": 11}}
        child = {"id": 2, "source_system": "webui_runtime", "run": {"id": 22}}
        obligation = existing_child_obligation(parent, child)
        frozen = seal_intent(kind="terminal", origin={"run_id": 11},
            payload={"status": "partial_success"}, obligations=(obligation,))
        obligation["payload"]["parent_run_id"] = 999
        obligation["payload"]["payload"]["remaining_steps"].append("never-replay")
        actual = thaw(frozen.obligations)[0]
        self.assertEqual(11, actual["payload"]["parent_run_id"])
        self.assertEqual("2", actual["payload"]["child_source_id"])
        self.assertEqual([], actual["payload"]["payload"]["remaining_steps"])
