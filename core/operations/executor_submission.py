"""已提交并登记的许可只提供有限容量事实，不替代本地最终承载检查。"""
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class AdmittedCapacity:
    limit: int
    policy_revision: int
    permit_id: str
    execution_id: str


def capacity_for(execution):
    from core.operations import settlement
    from core.operations.execution_context import ExecutionContext

    if type(execution) is not ExecutionContext or execution.released:
        raise ValueError("执行容量必须来自未释放的原准入上下文")
    ticket = execution.settlement_ticket
    if (not isinstance(ticket, Mapping) or any(
            not ticket.get(key) or ticket[key] != getattr(execution, key)
            for key in ("permit_id", "execution_id", "execution_key"))):
        raise ValueError("执行容量缺少原许可票据身份")
    scopes = [scope for scope in execution.admission_scopes if scope.get("kind") == "global"]
    if (len(scopes) != 1 or scopes[0].get("key") != "deployment"
            or type(scopes[0].get("limit")) is not int or scopes[0]["limit"] < 1
            or scopes[0].get("units", 1) != 1 or type(execution.policy_revision) is not int
            or execution.policy_revision < 0):
        raise ValueError("执行容量缺少有效的全局额度快照")
    item = settlement.responsibility(execution)
    if (item is None or item.execution is not execution or item.ticket != ticket or item.released
            or item._callback_started or item.callback_active or item.callback_exited or item.intent is not None):
        raise ValueError("执行容量必须已登记且尚未启动业务")
    return AdmittedCapacity(scopes[0]["limit"], execution.policy_revision,
                            execution.permit_id, execution.execution_id)
