// @vitest-environment jsdom
import { mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { OperationTask, TaskDiagnostic } from '../../api/tasks';
import TaskTable from './TaskTable.vue';
import TaskFailure from './detail/TaskFailure.vue';

beforeEach(() => {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
});
afterEach(() => vi.unstubAllGlobals());

const diagnostic: TaskDiagnostic = {
  schema_version: 1,
  catalog_version: 1,
  origin: 'structured',
  scope: {
    task_type: 'team_accept',
    task_id: '101',
    run_id: '102',
    run_uuid: 'team-run',
    execution_id: 'team-execution',
    attempt_id: null,
  },
  basis: {
    source_token: 'team-fixture',
    terminal_status: 'failed',
    execution_id: 'team-execution',
    completed_at: null,
    evidence_tokens: [],
  },
  primary: {
    category: 'transport',
    reason_code: 'team_auth_transport_timeout',
    kind: 'error',
    resolution: 'identified',
    component: 'openai_auth',
    location: {
      step_id: 'cookie_token_probe',
      stage: 'cookie_token_probe',
      operation: 'team_auth',
      request_id: null,
      route_attempt_no: null,
      evidence_ref: null,
    },
    evidence: { source: 'run_result', refs: [] },
  },
  actions: [],
  issues: [],
  related_causes: [],
  aggregate: null,
  last_success: null,
  last_observed_stage: 'member_auth',
};

describe('Team 认证诊断中文位置', () => {
  it('会话权限探测失败在列表和详情中均显示中文停止位置', () => {
    const task: OperationTask = {
      id: '101',
      task_type: 'team_accept',
      status: 'failed',
      source_system: 'team_management',
      failure_stage: 'network',
      current_stage: 'complete',
      diagnostic_state: 'ready',
      diagnostic_revision: 1,
      diagnostic,
    };
    const detail = mount(TaskFailure, { props: { execution: task, status: 'failed' } });
    const table = mount(TaskTable, {
      props: {
        items: [task],
        selected: new Set<string>(),
        loading: false,
        busy: false,
        error: '',
      },
    });
    try {
      const location = detail.findAll('p').find((element) => element.text().startsWith('停止位置：'));
      expect(location?.text()).toBe('停止位置：核验会话工作区权限 · Team 身份认证');
      const step = table.get('td[data-label="当前步骤"]');
      expect(step.text()).toContain('停止于 核验会话工作区权限 · Team 身份认证');
      expect(step.text()).not.toContain('cookie_token_probe');
    } finally {
      detail.unmount();
      table.unmount();
    }
  });
});
