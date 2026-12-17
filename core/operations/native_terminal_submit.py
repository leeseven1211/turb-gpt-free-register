"""原生结算的有限提交类型；候选提示仅用于分组，不提供持久写入授权。"""
from collections.abc import Mapping
from dataclasses import dataclass, field

from .settlement_contracts import SettlementDomain, SettlementIntent


def _positive(value):
    return value if type(value) is int and value > 0 else 0


@dataclass(frozen=True)
class NativeTerminalSubmit:
    domain: SettlementDomain = field(repr=False)
    run_id: int
    task_id: int
    account_id: int
    batch_id: int
    target_id: int
    execution_id: str
    run_uuid: str
    task_uuid: str
    source_system: str
    task_type: str
    resource_family: str
    special: bool = False

    @classmethod
    def for_execution(cls, execution, *, domain):
        run = getattr(execution, 'claimed_run', {})
        run = run if isinstance(run, Mapping) else {}
        data = run.get('data')
        data = data if isinstance(data, Mapping) else {}
        return cls(domain, *(_positive(run.get(key)) for key in ('id', 'task_id', 'account_id', 'batch_id')),
            _positive(data.get('bulk_target_round_id')), str(getattr(execution, 'execution_id', '')),
            str(run.get('run_uuid') or ''), str(run.get('task_uuid') or ''),
            str(run.get('source_system') or ''), str(run.get('task_type') or getattr(execution, 'task_type', '')),
            str(run.get('resource_family') or ''),
            bool(run.get('parent_task_id') or run.get('source_job_id') or run.get('registration_run_id')
                 or {'remote_intent', 'remote_receipt', 'source_job_id', 'registration_run_id'}.intersection(data)))

    def eligible(self, intent):
        if (not isinstance(intent, SettlementIntent) or self.special
                or type(self.domain) is not SettlementDomain
                or self.source_system != 'native_operations' or self.task_type != 'plan_check'
                or self.resource_family != 'openai_interactive'
                or not all(type(value) is int and value > 0 for value in
                           (self.run_id, self.task_id, self.account_id, self.batch_id, self.target_id))):
            return False
        origin, payload = intent.origin, intent.payload
        return bool(intent.kind == 'terminal' and payload.get('status') == 'success'
            and not payload.get('error') and not payload.get('force_terminate') and 'diagnostic' not in payload
            and origin.get('lease_requirement') == 'final' and origin.get('lease_token')
            and origin.get('domain_id') == self.domain.domain_id
            and origin.get('run_id') == self.run_id and origin.get('task_id') == self.task_id
            and origin.get('execution_id') == self.execution_id and self.execution_id
            and origin.get('run_uuid') == self.run_uuid and self.run_uuid
            and origin.get('task_uuid') == self.task_uuid and self.task_uuid
            and origin.get('permit_id') and origin.get('ticket_id'))

    def actors(self):
        return self.run_id, self.task_id, self.account_id, self.target_id

    def __call__(self, intent, deadline):
        from core.storage.operations.settlements import submit_intent

        return submit_intent(intent, domain=self.domain, deadline=deadline)
