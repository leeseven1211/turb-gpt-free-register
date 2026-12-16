// @vitest-environment jsdom
import { mount } from '@vue/test-utils';
import { afterEach, describe, expect, it } from 'vitest';
import type { OperationTask } from '../../api/tasks';
import TaskTable from './TaskTable.vue';
import { taskResultSummary } from './resultSummary';
import { taskListStatus } from './statusDisplay';
import { teamWaitPresentation } from './teamWaitPresentation';

const teamTask = (patch: Partial<OperationTask> = {}): OperationTask => ({
  id: '545705',
  task_type: 'team_member_remove',
  source_system: 'team_management',
  status: 'queued',
  target_status: 'pending',
  account_id: null,
  admission_wait_reasons: [{ code: 'account_busy' }],
  ...patch,
});
afterEach(() => localStorage.clear());

describe('Team 等待说明按当前执行原因展示', () => {
  it.each([
    ['waiting_child', '等待子任务结果', '进行中'],
    ['waiting_summary', '正在汇总结果', '进行中'],
    ['waiting_account', '等待管理账号空闲', '排队中'],
    ['waiting_sync', '等待工作区同步', '排队中'],
    ['waiting_capacity', '等待可用席位', '排队中'],
    ['waiting_remote', '等待远端结果', '进行中'],
    ['runtime_execution_paused', '等待执行恢复', '排队中'],
    ['execution_scope_entry_failed', '等待执行恢复', '排队中'],
  ] as const)('%s 优先于通用账号占用原因', (waiting_reason, label, statusLabel) => {
    const task = teamTask({ waiting_reason });
    const before = structuredClone(task);
    const { execution } = taskListStatus(task);
    expect(execution.label).toBe(statusLabel);
    expect(execution.secondary).toBe(label);
    expect(taskResultSummary(task)).toEqual({ label, tone: 'warning' });
    expect([...label].length).toBeLessThanOrEqual(10);
    expect(task).toEqual(before);
  });

  it.each([
    ['team_member_remove', '等待管理账号空闲'],
    ['team_sync', '等待管理账号空闲'],
    ['team_member_leave', '等待成员账号空闲'],
    ['team_accept', '等待成员账号空闲'],
    ['team_join', '等待操作账号空闲'],
  ])('%s 的真实账号等待说明使用对应身份', (task_type, label) => {
    expect(teamWaitPresentation(teamTask({ task_type, waiting_reason: 'waiting_account' }))?.label).toBe(
      label,
    );
  });

  it('没有账号范围的主任务不把通用准入阻塞展示成账号占用', () => {
    const task = teamTask();
    expect(teamWaitPresentation(task)).toEqual({ label: '等待执行条件', active: false });
    expect(taskListStatus(task).execution.secondary).toBe('等待执行条件');
    expect(taskResultSummary(task).label).toBe('等待执行条件');
  });

  it('旧接口只在明确存在子任务动作时使用子任务等待说明', () => {
    const task = teamTask({ next_actions: [{ action: 'await_child' }] });
    expect(taskListStatus(task).execution.secondary).toBe('等待子任务结果');
    expect(taskResultSummary(task).label).toBe('等待子任务结果');
    const otherWait = teamTask({ admission_wait_reasons: [{ code: 'global_capacity' }] });
    Reflect.set(otherWait, 'waiting_reason', 'future_reason');
    expect(teamWaitPresentation(otherWait)).toBeNull();
    expect(taskResultSummary(otherWait).label).toBe('等待全局空位');
  });

  it.each(['success', 'failed', 'cancelled', 'interrupted', 'running', 'settling'])(
    '%s 不沿用上次退队的等待说明',
    (status) => {
      const task = teamTask({ status, waiting_reason: 'waiting_child' });
      expect(teamWaitPresentation(task)).toBeNull();
      expect(taskListStatus(task).execution.secondary).not.toBe('等待子任务结果');
      expect(taskResultSummary(task).label).not.toBe('等待子任务结果');
    },
  );

  it('非 Team 任务保留原等待显示', () => {
    const task = teamTask({ source_system: 'native_operations', waiting_reason: 'waiting_child' });
    expect(teamWaitPresentation(task)).toBeNull();
    expect(taskListStatus(task).execution.secondary).toBe('账号正由其他任务使用');
    expect(taskResultSummary(task).label).toBe('等待账号空闲');
  });

  it('Team 子任务带账号但缺少账号范围证据时使用中性准入等待说明', () => {
    const task = teamTask({ account_id: '198', parent_task_id: '545704' });
    expect(teamWaitPresentation(task)).toEqual({ label: '等待执行条件', active: false });
    expect(taskListStatus(task).execution.secondary).toBe('等待执行条件');
    expect(taskResultSummary(task).label).toBe('等待执行条件');
  });

  it('Team 子任务的准入记录明确指向账号范围时展示账号身份', () => {
    const task = teamTask({
      account_id: '198',
      parent_task_id: '545704',
      admission_wait_reasons: [{ code: 'account_busy', scope_kind: 'account' }],
    });
    expect(teamWaitPresentation(task)).toEqual({ label: '等待管理账号空闲', active: false });
    expect(taskListStatus(task).execution.secondary).toBe('等待管理账号空闲');
    expect(taskResultSummary(task).label).toBe('等待管理账号空闲');
    expect(teamWaitPresentation({ ...task, task_type: 'team_member_leave' })?.label).toBe('等待成员账号空闲');
  });

  it('Team 等待状态和调试暂停状态各自显示一条说明', () => {
    const task = teamTask({ status: 'waiting', waiting_reason: 'runtime_execution_paused' });
    expect(taskListStatus(task).execution).toMatchObject({ label: '进行中', secondary: '等待执行恢复' });
    const debug = { ...task, debug_pause: { reason: 'manual' } };
    expect(teamWaitPresentation(debug)).toBeNull();
    expect(taskListStatus(debug).execution).toMatchObject({ label: '已暂停', secondary: '等待结束调试' });
    expect(taskResultSummary(debug)).toEqual({ label: '调试已暂停', tone: 'warning' });
  });

  it('列表显示业务等待进度时保留原始状态和操作资格，并以 Team 作为主任务目标', async () => {
    const task = teamTask({
      waiting_reason: 'waiting_child',
      team_id: '9007199254740995',
      current_stage_label: '进入队列',
    });
    const wrapper = mount(TaskTable, {
      props: { items: [task], selected: new Set<string>(), loading: false, busy: false, error: '' },
    });
    try {
      const execution = wrapper.get('td[data-label="执行状态"]');
      expect(execution.get('.tc-badge').text()).toBe('进行中');
      expect(execution.findAll('.tc-subline')).toHaveLength(1);
      expect(execution.get('.tc-subline').text()).toBe('等待子任务结果');
      expect(wrapper.get('td[data-label="结果 / 错误"]').text()).toBe('等待子任务结果');
      expect(wrapper.get('td[data-label="当前步骤"]').text()).toContain('等待子任务结果');
      expect(wrapper.get('td[data-label="当前步骤"]').text()).not.toContain('进入队列');
      expect(wrapper.get('td[data-label="目标"]').text()).toBe('Team #9007199254740995');
      expect(execution.get('.tc-badge').attributes('title')).toContain('queued');
      expect(wrapper.get('td[data-label="操作"]').text()).toBe('详情');
      await wrapper.get('.tc-task-id').trigger('click');
      expect(wrapper.emitted('detail')).toEqual([['545705']]);
      expect(task.status).toBe('queued');
    } finally {
      wrapper.unmount();
    }
  });
});
