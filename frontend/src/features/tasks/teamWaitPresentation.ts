interface TeamWaitExecution {
  source_system?: string | null;
  status?: string | null;
  task_type?: unknown;
  account_id?: unknown;
  waiting_reason?: unknown;
  debug_pause?: unknown;
  admission_wait_reason?: string | null;
  admission_wait_reasons?: readonly { code?: string | null; scope_kind?: unknown }[];
  next_actions?: readonly { action?: string }[];
}

export interface TeamWaitPresentation {
  label: string;
  active: boolean;
}

function accountWaitLabel(taskType: unknown): string {
  if (['team_member_leave', 'team_accept'].includes(String(taskType))) return '等待成员账号空闲';
  if (
    [
      'team_probe',
      'team_sync',
      'team_reverify',
      'team_member_roles',
      'team_member_remove',
      'team_invite',
    ].includes(String(taskType))
  )
    return '等待管理账号空闲';
  return '等待操作账号空闲';
}

/** 业务等待说明使用服务端的当前执行原因，不以通用准入阻塞代替父子任务进度。 */
export function teamWaitPresentation(execution: TeamWaitExecution): TeamWaitPresentation | null {
  if (
    execution.source_system !== 'team_management' ||
    execution.debug_pause ||
    !['queued', 'waiting'].includes(String(execution.status))
  )
    return null;
  const reason = execution.waiting_reason;
  if (reason === 'waiting_child') return { label: '等待子任务结果', active: true };
  if (reason === 'waiting_summary') return { label: '正在汇总结果', active: true };
  if (reason === 'waiting_account') return { label: accountWaitLabel(execution.task_type), active: false };
  if (reason === 'waiting_sync') return { label: '等待工作区同步', active: false };
  if (reason === 'waiting_capacity') return { label: '等待可用席位', active: false };
  if (reason === 'waiting_remote') return { label: '等待远端结果', active: true };
  if (['runtime_execution_paused', 'execution_scope_entry_failed'].includes(String(reason))) {
    return { label: '等待执行恢复', active: false };
  }
  // 旧接口尚未提供执行等待字段时，只采用明确的子任务动作；不从任务类型推断阶段。
  if (!reason && execution.next_actions?.some((action) => action.action === 'await_child')) {
    return { label: '等待子任务结果', active: true };
  }
  const admission = execution.admission_wait_reasons?.[0];
  if ((admission?.code || execution.admission_wait_reason) === 'account_busy') {
    return {
      label: admission?.scope_kind === 'account' ? accountWaitLabel(execution.task_type) : '等待执行条件',
      active: false,
    };
  }
  return null;
}
