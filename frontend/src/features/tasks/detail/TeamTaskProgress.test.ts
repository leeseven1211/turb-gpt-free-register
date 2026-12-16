import { mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { TaskProgress as Progress } from '../../../api/tasks';
import TaskProgress from './TaskProgress.vue';

const childId = '9007199254740993';
const childRun = '9007199254740995';
const progress = (taskType: string, status = 'queued'): Progress => ({
  task_id: 1,
  run_id: 10,
  revision: '1',
  main_steps: [],
  outcome: {
    status: 'queued',
    is_coordinator: true,
    child_tasks: [
      { task_id: childId, run_id: childRun, task_type: taskType, label: '成员 #63', status, available: true },
    ],
  },
});
const props = { filter: null, active: true, context: '1:10' };
const close = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, 'close');
beforeEach(() =>
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value(this: HTMLDialogElement) {
      this.open = false;
    },
  }),
);
afterEach(() => {
  if (close) Object.defineProperty(HTMLDialogElement.prototype, 'close', close);
  else Reflect.deleteProperty(HTMLDialogElement.prototype, 'close');
});

describe('Team 主任务的执行明细', () => {
  it.each(['team_member_remove', 'team_probe', 'team_sync', 'team_reverify', 'team_join_request'])(
    '%s 的主运行提供子任务明细和精确跳转',
    async (taskType) => {
      const wrapper = mount(TaskProgress, { props: { ...props, taskType, progress: progress(taskType) } });
      expect(wrapper.get('.tc-team-child-tasks').text()).toContain('子任务明细');
      expect(wrapper.get('.tc-team-child-task__main').text()).toContain('成员 #63');
      expect(wrapper.find('.tc-progress-track').exists()).toBe(false);
      await wrapper.get('.tc-team-child-task button').trigger('click');
      expect(wrapper.emitted('child')).toEqual([[childId, childRun]]);
      wrapper.unmount();
    },
  );

  it('成员移出等待态说明具体动作，并采用服务端给出的汇总和恢复提示', async () => {
    const wrapper = mount(TaskProgress, {
      props: { ...props, taskType: 'team_member_remove', progress: progress('team_member_remove') },
    });
    expect(wrapper.get('.tc-team-child-tasks__heading').text()).toContain('等待成员移出');
    await wrapper.setProps({
      progress: progress('team_member_remove', 'success'),
      waitLabel: '正在汇总结果',
    });
    expect(wrapper.get('.tc-team-child-tasks__heading').text()).toContain('正在汇总结果');
    await wrapper.setProps({ waitLabel: '等待执行恢复' });
    expect(wrapper.get('.tc-team-child-tasks__heading').text()).toContain('等待执行恢复');
    wrapper.unmount();
  });

  it('顺序移出两人仅返回第一项已完成时，不推断尚未派发成员也已完成', () => {
    // 响应没有完整目标总数，当前子项终态不足以证明整批已进入汇总。
    const wrapper = mount(TaskProgress, {
      props: {
        ...props,
        taskType: 'team_member_remove',
        progress: progress('team_member_remove', 'success'),
      },
    });
    expect(wrapper.get('.tc-team-child-tasks__heading').text()).toContain('执行中');
    expect(wrapper.get('.tc-team-child-tasks__heading').text()).not.toContain('正在汇总结果');
    wrapper.unmount();
  });

  it('子任务执行页继续展示自身阶段，不再嵌套协调列表', () => {
    const data = progress('team_member_remove', 'running');
    data.outcome.is_coordinator = false;
    data.outcome.child_tasks = [];
    data.main_steps = [{ id: 'member_remove', label: '移出成员', state: 'running' }];
    const wrapper = mount(TaskProgress, {
      props: { ...props, taskType: 'team_member_remove', progress: data },
    });
    expect(wrapper.find('.tc-team-child-tasks').exists()).toBe(false);
    expect(wrapper.get('.tc-progress-track').text()).toContain('移出成员');
    wrapper.unmount();
  });

  it('父任务终态保持已确认结果，不受遗留等待提示覆盖', () => {
    const data = progress('team_member_remove', 'success');
    data.outcome.status = 'success';
    const wrapper = mount(TaskProgress, {
      props: { ...props, taskType: 'team_member_remove', progress: data, waitLabel: '等待子任务结果' },
    });
    expect(wrapper.get('.tc-team-child-tasks__heading').text()).toContain('已完成');
    expect(wrapper.get('.tc-team-child-tasks__heading').text()).not.toContain('等待子任务结果');
    wrapper.unmount();
  });
});
