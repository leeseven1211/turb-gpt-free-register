import { mount } from '@vue/test-utils';
import { beforeAll, describe, expect, it } from 'vitest';
import { phaseMarkers, phaseRelations, phaseState, phaseSteps } from './flowPresentation';
import type { Step } from './model';
import TaskProgress from './TaskProgress.vue';
import TaskFailure from './TaskFailure.vue';
import StepEvidence from './StepEvidence.vue';
import StepRelations from './StepRelations.vue';

beforeAll(() => {
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open');
  };
});

const execution = (extra: Partial<NonNullable<Step['execution']>> = {}): NonNullable<Step['execution']> => ({
  kind: 'stage',
  condition: null,
  dependency_state: 'unknown',
  waits_for: [],
  parallel_group: null,
  retry: { state: 'unknown', attempt_count: null, event_ids: [] },
  source: 'runtime_contract',
  ...extra,
});
const step = (extra: Partial<Step> = {}): Step => ({
  id: 'auth',
  label: '登录验证',
  state: 'success',
  ...extra,
});

describe('阶段与依赖展示', () => {
  it('业务完成有记录缺口时卡片保留完成结果并逐项说明缺口', () => {
    const data = step({
      id: 'authenticate',
      label: '登录与身份验证',
      record_status: 'gaps',
      record_gaps: [{ step_id: 'password', reason: '子阶段已开始，但缺少结束事件' }],
    });
    expect(phaseState(data)).toBe('已完成 · 过程记录有缺口');
    expect(phaseRelations(data)).toContainEqual({
      label: '过程记录',
      value: 'password：子阶段已开始，但缺少结束事件',
    });
    const wrapper = mount(TaskProgress, {
      props: {
        progress: {
          task_id: 1,
          run_id: 2,
          revision: 'gap',
          main_steps: [data],
          outcome: { status: 'success' },
        },
        filter: null,
        active: false,
        context: '1:2',
      },
    });
    expect(wrapper.get('.tc-step-meta').text()).toContain('已完成 · 过程记录有缺口');
    expect(wrapper.get('.tc-step-select').attributes('title')).toContain(
      'password：子阶段已开始，但缺少结束事件',
    );
    wrapper.unmount();
  });
  it('重试恢复仍显示记录缺口，未知记录不声称完整或未触发', () => {
    const recovered = step({
      record_status: 'gaps',
      execution: execution({ retry: { state: 'recovered', attempt_count: 2, event_ids: [] } }),
    });
    expect(phaseState(recovered)).toBe('重试已恢复 · 过程记录有缺口');
    expect(phaseState(step({ state: 'pending', record_status: 'unknown' }))).toBe('未开始');
  });

  it('有首次记录仍不能推断依赖或并行，不重排阶段', () => {
    const steps = [
      step({ id: 'query', observed_order: 2, execution: execution() }),
      step({ observed_order: 1 }),
    ];
    expect(phaseSteps(steps)).toEqual(steps);
    expect(phaseRelations(steps[0]!)).toContainEqual({ label: '首次记录', value: '第 2 个被记录的阶段' });
    expect(phaseRelations(steps[0]!)).toContainEqual({
      label: '关系记录',
      value: '没有足够证据确定依赖或并行关系',
    });
    expect(phaseMarkers(steps[0]!)).not.toContain('并行分支');
  });
  it('区分未触发条件与缺少记录，并保留条件跳过阶段', () => {
    const disabled = step({
      state: 'skipped',
      execution: execution({
        kind: 'conditional',
        condition: { label: '启用套餐查询', state: 'not_met', evidence: 'run_config' },
      }),
    });
    const unknown = step({
      id: 'unknown',
      state: 'pending',
      execution: execution({
        kind: 'conditional',
        condition: { label: '启用同步', state: 'unknown', evidence: '' },
      }),
    });
    expect(phaseSteps([disabled, unknown, step({ state: 'skipped', id: 'unused' })])).toEqual([
      disabled,
      unknown,
    ]);
    expect(phaseState(disabled)).toBe('条件未满足');
    expect(phaseRelations(unknown)).toContainEqual({ label: '触发条件', value: '启用同步 · 未确认' });
    const childCondition = {
      ...disabled,
      execution: execution({ ...disabled.execution, kind: 'child_task' }),
    };
    expect(phaseSteps([childCondition])).toEqual([childCondition]);
  });
  it('区分等待子任务、未执行、前置失败与依赖满足', () => {
    const child = step({
      execution: execution({
        kind: 'child_task',
        dependency_state: 'waiting',
        waits_for: [{ task_id: 2, status: 'running', evidence: 'child_summary' }],
      }),
    });
    expect(phaseState(child)).toBe('等待子任务');
    const waitingUnexecuted = step({
      state: 'not_executed',
      execution: execution({
        kind: 'child_task',
        dependency_state: 'waiting',
        waits_for: [{ task_id: 2, status: 'running', evidence: 'child_summary' }],
      }),
    });
    expect(phaseState(waitingUnexecuted)).toBe('未执行 · 等待子任务');
    const failedChild = step({
      state: 'success',
      execution: execution({
        kind: 'child_task',
        dependency_state: 'blocked',
        waits_for: [{ task_id: 2, status: 'failed', evidence: 'child_summary' }],
      }),
    });
    expect(phaseState(failedChild)).toBe('子任务未完成');
    expect(phaseRelations(failedChild)).toContainEqual({ label: '依赖状态', value: '子任务未成功完成' });
    const blockedDownstream = step({
      state: 'not_executed',
      execution: execution({ dependency_state: 'blocked' }),
    });
    expect(phaseState(blockedDownstream)).toBe('未执行');
    expect(phaseRelations(blockedDownstream)).toContainEqual({ label: '依赖状态', value: '前置阶段失败' });
    const ready = step({
      depends_on: ['preflight'],
      execution: execution({ dependency_state: 'satisfied' }),
    });
    expect(phaseState(ready)).toBe('已完成');
    expect(phaseRelations(ready, [step({ id: 'preflight', label: '配置预检' })])).toContainEqual({
      label: '依赖阶段',
      value: '配置预检',
    });
  });
  it('多个正常阶段实例不描述为重试，无 ID 子任务不拼接空标识', () => {
    const data = step({
      execution: execution(),
      step_instances: [
        { state: 'success', message: 'JP 查询' },
        { state: 'success', message: 'IN 查询' },
      ],
    });
    const wrapper = mount(StepEvidence, { props: { step: data } });
    expect(wrapper.text()).toContain('阶段实例（2）');
    expect(wrapper.text()).not.toContain('尝试');
    wrapper.unmount();
    const relation = mount(StepRelations, {
      props: { step: step({ execution: execution({ waits_for: [{ evidence: 'awaiting_steps' }] }) }) },
    });
    expect(relation.text()).toContain('子任务关联标识未记录');
    expect(relation.text()).not.toContain('#');
    relation.unmount();
  });
  it('只显示显式并行与实际重试次数，不以事件数量替代次数', () => {
    const retry = { state: 'observed' as const, attempt_count: null, event_ids: ['1', '2', '3'] };
    const retried = step({ execution: execution({ parallel_group: 'account-enrichment', retry }) });
    expect(phaseMarkers(retried)).toEqual(['并行分支', '有重试记录']);
    expect(phaseRelations(retried)).toContainEqual({ label: '重试', value: '有重试记录' });
    const recovered = step({
      execution: execution({ retry: { ...retry, state: 'recovered', attempt_count: 2 } }),
    });
    expect(phaseState(recovered)).toBe('重试已恢复');
    expect(phaseRelations(recovered)).toContainEqual({ label: '重试', value: '重试已恢复 · 2 次尝试' });
  });
  it('紧凑阶段保留筛选行为，依赖说明默认折叠且不显示固定步骤编号', async () => {
    const data = step({
      execution: execution({
        kind: 'conditional',
        condition: { label: '启用登录', state: 'met', evidence: 'stage_event' },
      }),
    });
    const wrapper = mount(TaskProgress, {
      props: {
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          main_steps: [data],
          outcome: { status: 'success' },
        },
        filter: null,
        active: true,
        context: '1:10',
      },
    });
    expect(wrapper.find('.tc-flow-relations').attributes('open')).toBeUndefined();
    expect(wrapper.find('.tc-step-index').exists()).toBe(false);
    expect(wrapper.find('.tc-progress-track').attributes('aria-label')).toContain('排列不代表固定顺序');
    await wrapper.find('.tc-step-select').trigger('click');
    expect(wrapper.emitted('filter')).toEqual([['auth']]);
    await wrapper.setProps({ filter: 'auth' });
    await wrapper.find('.tc-step-select').trigger('click');
    expect(wrapper.emitted('filter')?.[1]).toEqual([null]);
    wrapper.unmount();
  });
  it('Codex 补跑与其他任务类型统一渲染语义阶段卡片，包含未执行与记录不完整阶段', () => {
    const wrapper = mount(TaskProgress, {
      props: {
        taskType: 'codex_retry',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          source: 'explicit',
          outcome: { status: 'failed' },
          main_steps: [
            step({ id: 'callback', label: '接收 OAuth 回调', observed_order: 1 }),
            step({ id: 'phone_verify', label: '短信验证', state: 'skipped', observed_order: 2 }),
            step({ id: 'sync', label: '上传并启用 Sub2API', state: 'failed', observed_order: 3 }),
            step({ id: 'credential', label: '确认远端凭证', state: 'running', observed_order: 4 }),
            step({
              id: 'consent',
              label: '确认授权',
              state: 'pending',
              display_status: 'record_incomplete',
              evidence: 'unobserved',
              event_ids: ['99'],
            }),
            step({
              id: 'persist',
              label: '保存凭证',
              state: 'not_executed',
              depends_on: ['sync'],
              execution: execution({ dependency_state: 'blocked' }),
            }),
          ],
        },
      },
    });
    expect(wrapper.find('.tc-progress-track--codex').exists()).toBe(false);
    expect(wrapper.find('.tc-step-status').exists()).toBe(false);
    expect(wrapper.get('.tc-progress-heading small').text()).toBe('按实际执行顺序与依赖排列');
    const cards = wrapper.findAll('.tc-step');
    expect(cards).toHaveLength(5);
    expect(cards.every((card) => card.find('.tc-step-dot').exists())).toBe(true);
    expect(cards.map((card) => card.classes().find((name) => name.startsWith('tc-step--')) || '')).toEqual([
      'tc-step--success',
      'tc-step--failed',
      'tc-step--running',
      'tc-step--record_incomplete',
      'tc-step--not_executed',
    ]);
    expect(cards.map((card) => card.get('.tc-step-meta').text())).toEqual([
      '已完成',
      '失败',
      '执行中',
      '记录不完整',
      '未执行',
    ]);
    expect(wrapper.get('.tc-progress-track').text()).toContain('确认授权');
    expect(wrapper.get('.tc-progress-track').text()).toContain('保存凭证');
    expect(wrapper.get('.tc-progress-track').text()).toContain('前置：上传并启用 Sub2API');
    expect(wrapper.get('.tc-progress-track').text()).not.toContain('短信验证');
    expect(wrapper.get('.tc-flow-relations').text()).toContain('6 个阶段');
    expect(wrapper.get('.tc-flow-relations').text()).toContain('短信验证');
    wrapper.unmount();
  });
  it('team_join 父任务用子任务执行列表替换阶段卡片，并保留大整数引用', async () => {
    const wrapper = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: {
            status: 'running',
            child_tasks: [
              {
                task_id: '9007199254740993',
                run_id: '9223372036854775807',
                task_type: 'team_invite',
                status: 'success',
                current_stage: 'invite',
                current_stage_label: '发送邀请',
                duration_ms: 1200,
              },
              {
                task_id: '9007199254740995',
                run_id: '9223372036854775809',
                task_type: 'team_accept',
                status: 'failed',
                current_stage: 'persist',
                current_stage_label: '保存认证上下文',
                duration_ms: 2300,
                error_message: '成员认证失败',
              },
            ],
          },
          main_steps: Array.from({ length: 7 }, (_, index) => step({ id: `team-${index}` })),
        },
      },
    });
    expect(wrapper.find('.tc-progress-track').exists()).toBe(false);
    expect(wrapper.find('.tc-flow-relations').exists()).toBe(false);
    const rows = wrapper.findAll('.tc-team-child-task');
    expect(rows).toHaveLength(2);
    expect(rows[0]!.text()).toContain('发送邀请');
    expect(rows[0]!.text()).toContain('9007199254740993');
    expect(rows[0]!.text()).toContain('已完成');
    expect(rows[0]!.text()).toContain('发送邀请');
    expect(rows[0]!.text()).toContain('1.2 秒');
    expect(rows[1]!.text()).toContain('成员认证、接受邀请与保存');
    expect(rows[1]!.text()).toContain('失败');
    expect(rows[1]!.text()).toContain('成员认证失败');
    await rows[0]!.get('button').trigger('click');
    expect(wrapper.emitted('child')).toEqual([['9007199254740993', '9223372036854775807']]);
    wrapper.unmount();
  });
  it('角色父任务逐成员展示结果、失败原因和准确子任务跳转', async () => {
    const wrapper = mount(TaskProgress, {
      props: {
        taskType: 'team_member_roles',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: {
            status: 'partial_success',
            is_coordinator: true,
            child_tasks: [
              {
                task_id: '9007199254740993',
                run_id: '9223372036854775807',
                task_type: 'team_member_roles',
                label: 'friend@example.test',
                member_id: '9007199254740999',
                status: 'success',
                current_stage_label: '保存成员角色',
                available: true,
              },
              {
                task_id: '9007199254740995',
                run_id: '9223372036854775806',
                task_type: 'team_member_roles',
                label: '成员 #9007199254740998',
                member_id: '9007199254740998',
                status: 'failed',
                current_stage_label: '调整成员角色',
                error_info: { cause_code: 'team_role_change_too_early' },
                error_message: 'Business 工作区创建满 30 天后才能调整 Owner',
                available: true,
              },
            ],
          },
          main_steps: [step()],
        },
      },
    });
    expect(wrapper.find('.tc-progress-track').exists()).toBe(false);
    expect(wrapper.get('.tc-team-child-tasks__heading strong').text()).toBe('部分完成');
    const rows = wrapper.findAll('.tc-team-child-task');
    expect(rows).toHaveLength(2);
    expect(rows[0]!.get('.tc-team-child-task__main strong').text()).toBe('friend@example.test');
    expect(rows[0]!.text()).toContain('已完成');
    expect(rows[1]!.get('.tc-team-child-task__main strong').text()).toBe('成员 #9007199254740998');
    expect(rows[1]!.text()).toContain('30 天');
    expect(rows[0]!.get('button').attributes('aria-label')).toBe('查看friend@example.test详情');
    await rows[1]!.get('button').trigger('click');
    expect(wrapper.emitted('child')).toEqual([['9007199254740995', '9223372036854775806']]);
    wrapper.unmount();
  });
  it('角色父任务保留超过 120 位成员的执行结果', async () => {
    const children = Array.from({ length: 121 }, (_, index) => ({
      task_id: String(1000 + index),
      run_id: String(2000 + index),
      task_type: 'team_member_roles',
      label: `成员 #${index + 1}`,
      status: 'success',
      available: true,
    }));
    const wrapper = mount(TaskProgress, {
      props: {
        taskType: 'team_member_roles',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: { status: 'success', is_coordinator: true, child_tasks: children },
          main_steps: [],
        },
      },
    });
    const rows = wrapper.findAll('.tc-team-child-task');
    expect(rows).toHaveLength(121);
    expect(rows[120]!.text()).toContain('成员 #121');
    await rows[120]!.get('button').trigger('click');
    expect(wrapper.emitted('child')).toEqual([[1120, 2120]]);
    wrapper.unmount();
  });
  it('单成员角色执行保留实际阶段，角色父任务空列表展示等待创建', () => {
    const child = mount(TaskProgress, {
      props: {
        taskType: 'team_member_roles',
        filter: null,
        active: true,
        context: '2:20',
        progress: {
          task_id: 2,
          run_id: 20,
          revision: '1',
          outcome: { status: 'running', is_coordinator: false, child_tasks: [] },
          main_steps: [step({ id: 'role_change', label: '调整成员角色', state: 'running' })],
        },
      },
    });
    expect(child.get('.tc-progress-track').text()).toContain('调整成员角色');
    expect(child.find('.tc-team-child-tasks').exists()).toBe(false);
    child.unmount();
    const parent = mount(TaskProgress, {
      props: {
        taskType: 'team_member_roles',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: { status: 'queued', is_coordinator: true, child_tasks: [] },
          main_steps: [],
        },
      },
    });
    expect(parent.get('.tc-team-child-tasks').text()).toContain('等待子任务创建');
    parent.unmount();
  });
  it('退出父任务展示成员身份、退出阶段、失败原因与详情跳转', async () => {
    const wrapper = mount(TaskProgress, {
      props: {
        taskType: 'team_member_leave',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: {
            status: 'partial_success',
            is_coordinator: true,
            child_tasks: [
              {
                task_id: '9007199254740993',
                run_id: '9223372036854775807',
                task_type: 'team_member_leave',
                label: 'member@example.test',
                member_id: '9007199254740999',
                status: 'success',
                current_stage: 'member_leave',
                available: true,
              },
              {
                task_id: '9007199254740995',
                run_id: '9223372036854775806',
                task_type: 'team_member_leave',
                label: '成员 #9007199254740998',
                status: 'failed',
                current_stage: 'member_leave',
                error_message: '成员退出请求未确认，可重跑继续核验',
                available: true,
              },
            ],
          },
          main_steps: [step()],
        },
      },
    });
    expect(wrapper.find('.tc-progress-track').exists()).toBe(false);
    const rows = wrapper.findAll('.tc-team-child-task');
    expect(rows).toHaveLength(2);
    expect(rows[0]!.get('.tc-team-child-task__main strong').text()).toBe('member@example.test');
    expect(rows[0]!.text()).toContain('退出工作区');
    expect(rows[1]!.text()).toContain('成员退出请求未确认');
    await rows[0]!.get('button').trigger('click');
    expect(wrapper.emitted('child')).toEqual([['9007199254740993', '9223372036854775807']]);
    wrapper.unmount();
  });
  it('退出任务使用中文名称并提示等待退出，单成员执行保留阶段', () => {
    const waiting = mount(TaskProgress, {
      props: {
        taskType: 'team_member_leave',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: {
            status: 'queued',
            is_coordinator: true,
            child_tasks: [
              { task_id: 2, run_id: 20, task_type: 'team_member_leave', status: 'queued', available: true },
            ],
          },
          main_steps: [],
        },
      },
    });
    expect(waiting.get('.tc-team-child-tasks__heading strong').text()).toBe('等待成员退出');
    expect(waiting.get('.tc-team-child-task__main strong').text()).toBe('Team 成员退出');
    waiting.unmount();
    const child = mount(TaskProgress, {
      props: {
        taskType: 'team_member_leave',
        filter: null,
        active: true,
        context: '2:20',
        progress: {
          task_id: 2,
          run_id: 20,
          revision: '1',
          outcome: {
            status: 'running',
            is_coordinator: false,
            child_tasks: [],
          },
          main_steps: [step({ id: 'member_leave', label: '退出工作区', state: 'running' })],
        },
      },
    });
    expect(child.find('.tc-team-child-tasks').exists()).toBe(false);
    expect(child.get('.tc-progress-track').text()).toContain('退出工作区');
    child.unmount();
  });
  it('team_join 等待态按父状态说明等待原因，不把不可用记录当作可跳转状态', async () => {
    const wrapper = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: {
            status: 'queued',
            child_tasks: [
              {
                task_id: '9007199254740993',
                run_id: '9223372036854775807',
                task_type: 'team_invite',
                status: 'queued',
              },
              {
                task_id: '9007199254740995',
                run_id: '9223372036854775809',
                task_type: 'team_accept',
                status: 'running',
                available: false,
              },
            ],
          },
          main_steps: [step()],
        },
      },
    });
    expect(wrapper.get('.tc-team-child-tasks__heading strong').text()).toBe('等待发送邀请');
    expect(wrapper.get('.tc-team-child-tasks__heading small').text()).toContain('整体状态：排队中');
    const unavailable = wrapper.findAll('.tc-team-child-task')[1]!;
    expect(unavailable.get('.tc-team-child-task__status').text()).toBe('记录不可用');
    expect(unavailable.text()).toContain('子任务记录不可用');
    expect(unavailable.get('button').attributes('disabled')).toBeDefined();
    await unavailable.get('button').trigger('click');
    expect(wrapper.emitted('child')).toBeUndefined();
    await wrapper.setProps({
      progress: {
        task_id: 1,
        run_id: 10,
        revision: '2',
        outcome: {
          status: 'running',
          child_tasks: [
            {
              task_id: '9007199254740995',
              run_id: '9223372036855809',
              task_type: 'team_accept',
              status: 'queued',
            },
          ],
        },
        main_steps: [step()],
      },
    });
    expect(wrapper.get('.tc-team-child-tasks__heading strong').text()).toBe('等待成员核验');
    wrapper.unmount();
  });
  it('team_join 没有子任务引用时只按父任务结果呈现，不编造子任务', () => {
    const waiting = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: { status: 'running' },
          main_steps: [step()],
        },
      },
    });
    expect(waiting.text()).toContain('等待子任务创建');
    expect(waiting.findAll('.tc-team-child-task')).toHaveLength(0);
    waiting.unmount();
    const success = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: { status: 'success' },
          main_steps: [step()],
        },
      },
    });
    expect(success.text()).toContain('本次无独立子任务');
    expect(success.findAll('.tc-team-child-task')).toHaveLength(0);
    success.unmount();
  });
  it('team_join 父任务终态优先于子任务状态，不以子任务运行或失败覆盖父结果', () => {
    const wrapper = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: {
            status: 'success',
            child_tasks: [
              {
                task_id: '9007199254740993',
                run_id: '9223372036854775807',
                task_type: 'team_invite',
                status: 'failed',
                error_message: '邀请失败',
              },
            ],
          },
          main_steps: [step()],
        },
      },
    });
    expect(wrapper.get('.tc-team-child-tasks__heading strong').text()).toBe('已完成');
    expect(wrapper.get('.tc-team-child-task__status').text()).toBe('失败');
    expect(wrapper.text()).toContain('邀请失败');
    wrapper.unmount();
  });
  it('team_join 缺少任务编号时保留子任务占位并禁止仅凭运行编号跳转', async () => {
    const wrapper = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: {
            status: 'running',
            child_tasks: [
              {
                task_id: null as unknown as string,
                run_id: '9223372036854775807',
                task_type: 'team_invite',
                status: 'running',
              },
            ],
          },
          main_steps: [step()],
        },
      },
    });
    const row = wrapper.get('.tc-team-child-task');
    expect(row.text()).toContain('发送邀请');
    expect(row.text()).toContain('任务编号缺失');
    expect(row.text()).toContain('运行 #9223372036854775807');
    expect(row.get('.tc-team-child-task__status').text()).toBe('记录不可用');
    expect(row.get('button').attributes('disabled')).toBeDefined();
    await row.get('button').trigger('click');
    expect(wrapper.emitted('child')).toBeUndefined();
    wrapper.unmount();
  });
  it('team_join 子任务已有失败证据时隐藏旧父阶段推断，但保留父任务独立真实错误', () => {
    const inferredFailure = {
      step_id: 'preflight',
      label: '配置预检',
      stage: 'preflight',
      message: 'Team 子任务未完成，可继续或重跑',
      evidence: 'inferred',
      error_info: {
        code: 'preflight_failure_diagnostics_missing',
        display_code: 'SYS-DIAG-PREFLIGHT',
        cause_summary: '配置预检阶段失败，诊断记录缺少错误细项',
      },
    };
    const child = {
      task_id: '537221',
      run_id: '540639',
      task_type: 'team_accept',
      status: 'failed',
      current_stage: 'state_check',
      current_stage_label: '核对业务事实',
      error_message: '网络服务异常 · 团队认证网络失败',
      error_info: { cause_summary: '团队认证网络失败' },
      available: true,
    };
    const wrapper = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        execution: { error_message: inferredFailure.message, error_info: inferredFailure.error_info },
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: { status: 'failed', child_tasks: [child] },
          failure: inferredFailure,
          main_steps: [],
        },
      },
    });
    expect(wrapper.text()).toContain('团队认证网络失败');
    expect(wrapper.text()).not.toContain('配置预检阶段失败');
    expect(wrapper.text()).not.toContain('SYS-DIAG-PREFLIGHT');
    wrapper.unmount();

    const withParentError = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        execution: { error_message: '父任务保存工作区失败', error_info: { cause_summary: '父任务独立错误' } },
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: { status: 'failed', child_tasks: [child] },
          failure: inferredFailure,
          main_steps: [],
        },
      },
    });
    expect(withParentError.text()).toContain('父任务独立错误');
    expect(withParentError.text()).not.toContain('配置预检阶段失败');
    withParentError.unmount();

    const withDifferentParentMessage = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        execution: { error_message: '父任务保存工作区失败', error_info: inferredFailure.error_info },
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: { status: 'failed', child_tasks: [child] },
          failure: inferredFailure,
          main_steps: [],
        },
      },
    });
    expect(withDifferentParentMessage.get('.tc-task-failure summary').text()).toContain('执行失败');
    expect(withDifferentParentMessage.get('.tc-task-failure pre').text()).toContain('父任务保存工作区失败');
    withDifferentParentMessage.unmount();

    const withExplicitParentFailure = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: { status: 'failed', child_tasks: [child] },
          failure: { ...inferredFailure, evidence: 'explicit', message: '父任务明确失败', error_info: null },
          main_steps: [],
        },
      },
    });
    expect(withExplicitParentFailure.text()).toContain('父任务明确失败');
    withExplicitParentFailure.unmount();

    const withoutAvailableChild = mount(TaskProgress, {
      props: {
        taskType: 'team_join',
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          outcome: {
            status: 'failed',
            child_tasks: [{ ...child, task_id: null as unknown as string, run_id: null, available: false }],
          },
          failure: inferredFailure,
          main_steps: [],
        },
      },
    });
    expect(withoutAvailableChild.text()).toContain('配置预检阶段失败');
    withoutAvailableChild.unmount();
  });
  it('当前阶段刚完成时衔接提示下一阶段，并按来源区分右上角副标题', async () => {
    const wrapper = mount(TaskProgress, {
      props: {
        filter: null,
        active: true,
        context: '1:10',
        progress: {
          task_id: 1,
          run_id: 10,
          revision: '1',
          source: 'explicit',
          outcome: { status: 'running' },
          current: { step_id: 'browser', label: '启动浏览器', state: 'success', next_label: '登录验证' },
          main_steps: [step({ id: 'browser', label: '启动浏览器', state: 'success' })],
        },
      },
    });
    expect(wrapper.get('.tc-progress-heading strong').text()).toBe(
      '当前：已完成启动浏览器 · 正在进入登录验证',
    );
    expect(wrapper.get('.tc-progress-heading small').text()).toBe('按实际执行顺序与依赖排列');
    await wrapper.setProps({
      progress: {
        task_id: 1,
        run_id: 10,
        revision: '1b',
        source: 'explicit',
        outcome: { status: 'running' },
        current: {
          step_id: 'password_completion',
          child_step_id: 'business_verification',
          label: '核验新 AT 业务身份',
          child_label: '核验新 AT 业务身份',
          state: 'running',
        },
        main_steps: [step({ id: 'password_completion', label: '保存与核验凭据', state: 'running' })],
      },
    });
    expect(wrapper.get('.tc-progress-heading strong').text()).toBe(
      '当前：保存与核验凭据 · 核验新 AT 业务身份',
    );
    await wrapper.setProps({
      progress: {
        task_id: 1,
        run_id: 10,
        revision: '2',
        source: 'insufficient_evidence',
        outcome: { status: 'running' },
        current: { step_id: 'phone_check', label: '检查手机验证', state: 'skipped' },
        main_steps: [],
      },
    });
    expect(wrapper.get('.tc-progress-heading strong').text()).toBe(
      '当前：已完成检查手机验证 · 正在进入下一阶段',
    );
    expect(wrapper.get('.tc-progress-heading small').text()).toBe('无细分阶段记录');
    await wrapper.setProps({
      progress: {
        task_id: 1,
        run_id: 10,
        revision: '3',
        source: 'legacy_derived',
        outcome: { status: 'success' },
        main_steps: [],
      },
    });
    expect(wrapper.get('.tc-progress-heading small').text()).toBe('历史记录还原');
    wrapper.unmount();
  });
  it('失败摘要将英文子阶段翻译为中文、去除重复阶段名并保留自动刷新 AT 主步骤', async () => {
    const wrapper = mount(TaskFailure, {
      props: {
        failure: { step_id: 'refresh_token', label: '刷新 AT', stage: 'email_otp', message: '验证码超时' },
      },
    });
    expect(wrapper.get('summary strong').text()).toBe('失败位置：刷新 AT · 邮箱验证');
    await wrapper.setProps({
      failure: { step_id: 'refresh_token', label: '刷新 AT', stage: 'login_password', message: '密码被拒' },
    });
    expect(wrapper.get('summary strong').text()).toBe('失败位置：刷新 AT · 账号密码');
    await wrapper.setProps({
      failure: { step_id: 'plan_check', label: '查询套餐', stage: 'plan_check', message: '查询失败' },
    });
    expect(wrapper.get('summary strong').text()).toBe('失败位置：查询套餐');
    await wrapper.setProps({
      failure: { step_id: 'preflight', label: 'preflight', stage: 'preflight', message: '预检失败' },
    });
    expect(wrapper.get('summary strong').text()).toBe('失败位置：配置预检');
    await wrapper.setProps({
      failure: {
        step_id: 'refresh_token',
        label: '刷新 AT',
        stage: 'email_otp',
        message: '自动刷新 AT 失败：验证码超时',
        error_info: {
          stage: 'plan_check',
          summary: '自动刷新 AT 失败：验证码超时',
          auto_refresh_at_failed: true,
        },
      },
    });
    expect(wrapper.get('summary strong').text()).toBe('失败位置：刷新 AT · 邮箱验证');
    wrapper.unmount();
  });
  it('共用泛化分类但原文不同的失败保留两个原因与原始证据', () => {
    const wrapper = mount(TaskFailure, {
      props: {
        failure: {
          label: '登录验证',
          message: '验证码过期',
          error_info: { summary: '登录失败', cause_summary: '验证码无效' },
        },
        execution: { error_message: '网络握手中断', error_info: { summary: '登录失败' } },
      },
    });
    expect(wrapper.find('summary').text()).toContain('验证码无效');
    expect(wrapper.find('.tc-failure-secondary').exists()).toBe(true);
    expect(wrapper.find('pre').text()).toContain('验证码过期');
    expect(wrapper.find('pre').text()).toContain('网络握手中断');
    wrapper.unmount();
  });
  it('相同具体分类也不能合并不同的原始失败，技术证据保留位置和子任务引用', () => {
    const wrapper = mount(TaskFailure, {
      props: {
        failure: {
          step_id: 'authenticate',
          label: '登录验证',
          stage: 'email_otp',
          event_id: 7,
          child_task_id: 20,
          message: '第一个邮箱等待超时',
          error_info: { cause_summary: '验证码等待超时' },
        },
        execution: { error_message: '第二个邮箱等待超时', error_info: { cause_summary: '验证码等待超时' } },
      },
    });
    expect(wrapper.find('.tc-failure-secondary').exists()).toBe(true);
    expect(wrapper.find('pre').text()).toContain('"stage": "email_otp"');
    expect(wrapper.find('pre').text()).toContain('"child_task_id": 20');
    expect(wrapper.find('pre').text()).toContain('第一个邮箱等待超时');
    expect(wrapper.find('pre').text()).toContain('第二个邮箱等待超时');
    wrapper.unmount();
  });
});
