"""仅记录既有停止或恢复决定，不参与取消和重跑判断。"""
from ..legacy import issue_from_code


def control_observation(*, interrupted: bool = False) -> dict:
    code = "worker_interrupted" if interrupted else "user.interrupted"
    return {
        "primary": issue_from_code(
            code, source="structured", authored={"component": "runtime" if interrupted else "operator"},
            refs=[{"kind": "run_result"}],
        ),
        "actions": [],
    }
