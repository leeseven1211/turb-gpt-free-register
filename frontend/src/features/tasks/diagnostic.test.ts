// @vitest-environment jsdom
import {DOMWrapper, flushPromises, mount} from '@vue/test-utils';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import TaskTable from './TaskTable.vue';
import TaskFailure from './detail/TaskFailure.vue';
import type {OperationTask} from '../../api/tasks';
beforeEach(() => {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
});
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });

const diagnostic = {
  schema_version: 1, catalog_version: 1, origin: 'structured',
  scope: {task_type: 'twofa_setup', task_id: '9007199254740993', run_id: '9007199254740994', run_uuid: 'run', execution_id: 'execution', attempt_id: null},
  basis: {source_token: 'source', terminal_status: 'failed', execution_id: 'execution', completed_at: null, evidence_tokens: []},
  primary: {category: 'account_state', reason_code: 'twofa_prior_activation_unconfirmed', kind: 'blocked', resolution: 'identified', component: 'account_setup',
    location: {step_id: 'twofa', stage: 'set_twofa', operation: 'twofa_candidate_check', request_id: null, route_attempt_no: null, evidence_ref: null},
    evidence: {source: 'run_result', refs: []}},
  actions: [{request_id: null, operation: 'mfa_activate', submission: 'not_submitted', response: 'not_applicable',
    business_result: 'not_applicable', local_result: 'not_attempted', evidence_ref: null}],
  issues: [], related_causes: [], aggregate: null, last_success: {step_id: 'network', stage: 'network', operation: 'allocate_route', request_id: null, route_attempt_no: null, evidence_ref: null}, last_observed_stage: null,
};
const task = {id: '9007199254740993', task_type: 'twofa_setup', status: 'failed', internal_status: 'request_unknown',
  source_system: 'native_operations', failure_stage: 'network', failure_stage_label: '分配网络', current_stage: 'network',
  error_message: '原始记录', next_actions: [{action: 'retry'}], diagnostic_state: 'ready', diagnostic_revision: 1, diagnostic} as OperationTask;

describe('规范诊断统一呈现', () => {
  it('已申请线路不覆盖实际业务停止点，悬停证据保留未提交事实', async () => {
    vi.useFakeTimers();
    const value = {...task, error_code: 'twofa_prior_activation_unconfirmed', error_info: {display_code: 'SETUP-PRIOR'}};
    const wrapper = mount(TaskTable, {attachTo: document.body, props: {items: [value], selected: new Set<string>(), loading: false, busy: false, error: ''}});
    try {
      expect(wrapper.get('td[data-label="结果 / 错误"]').text()).toContain('历史激活未确认');
      expect(wrapper.text()).not.toContain('失败于 分配网络');
      expect(wrapper.get('td[data-label="当前步骤"]').text()).toContain('2FA');
      expect(wrapper.get('td[data-label="操作"]').text()).toContain('重跑');
      await wrapper.get('button.tc-result-trigger').trigger('pointerenter', {pointerType: 'mouse'});
      await vi.advanceTimersByTimeAsync(180); await flushPromises();
      const page = new DOMWrapper(document.body);
      const details = page.get('.tc-result-popover');
      expect(details.text()).toContain('历史激活未确认');
      expect(details.text()).toContain('本次未提交新配置');
      expect(details.text()).toContain('原始记录');
      expect(details.text()).toContain('twofa_prior_activation_unconfirmed');
      expect(details.text()).toContain('SETUP-PRIOR');
    } finally { wrapper.unmount(); }
  });
  it('详情使用相同原因，保留原始记录且区分四个确认轴', () => {
    const wrapper = mount(TaskFailure, {props: {execution: task, status: 'failed'}});
    expect(wrapper.text()).toContain('历史激活未确认');
    expect(wrapper.text()).toContain('本次未提交新配置');
    expect(wrapper.text()).toContain('原始记录');
    expect(wrapper.text()).not.toContain('失败位置：分配网络');
    wrapper.unmount();
  });
  it('注册密码失败的规范认证步骤与进度使用相同中文名称', () => {
    const registration = {...task, task_type: 'registration', diagnostic: {...diagnostic,
      scope: {...diagnostic.scope, task_type: 'registration'}, primary: {...diagnostic.primary,
        location: {...diagnostic.primary.location, step_id: 'authenticate', stage: 'password', operation: 'password_create'}},
    }} as OperationTask;
    const wrapper = mount(TaskFailure, {props: {execution: registration, status: 'failed'}});
    const location = wrapper.findAll('p').find(element => element.text().startsWith('停止位置：'));
    expect(location?.text()).toBe('停止位置：登录验证 · 创建密码');
    wrapper.unmount();
    const table = mount(TaskTable, {props: {items: [registration], selected: new Set<string>(), loading: false, busy: false, error: ''}});
    expect(table.get('td[data-label="当前步骤"]').text()).toContain('登录验证 · 创建密码');
    expect(table.get('td[data-label="当前步骤"]').text()).not.toContain('authenticate');
    table.unmount();
  });
  it('Team 会话权限探测失败在列表和详情中均显示中文停止位置', () => {
    const team = {...task, task_type: 'team_accept', diagnostic: {...diagnostic,
      scope: {...diagnostic.scope, task_type: 'team_accept'}, primary: {...diagnostic.primary,
        category: 'transport', reason_code: 'team_auth_transport_timeout',
        location: {...diagnostic.primary.location, step_id: 'cookie_token_probe',
          stage: 'cookie_token_probe', operation: 'team_auth'}},
    }} as OperationTask;
    const wrapper = mount(TaskFailure, {props: {execution: team, status: 'failed'}});
    const table = mount(TaskTable, {props: {items: [team], selected: new Set<string>(), loading: false, busy: false, error: ''}});
    try {
      const location = wrapper.findAll('p').find(element => element.text().startsWith('停止位置：'));
      expect(location?.text()).toBe('停止位置：核验会话工作区权限 · Team 身份认证');
      const step = table.get('td[data-label="当前步骤"]');
      expect(step.text()).toContain('停止于 核验会话工作区权限 · Team 身份认证');
      expect(step.text()).not.toContain('cookie_token_probe');
    } finally { wrapper.unmount(); table.unmount(); }
  });
  it('过期诊断不再显示过期位置或确定原因', () => {
    const wrapper = mount(TaskTable, {props: {items: [{...task, diagnostic_state: 'stale', diagnostic: null}], selected: new Set<string>(), loading: false, busy: false, error: ''}});
    expect(wrapper.text()).toContain('诊断已过期');
    expect(wrapper.text()).not.toContain('失败于 分配网络');
    wrapper.unmount();
  });

});

describe('按实际结果显示浮窗', () => {
  it('成功查套餐的空诊断不能盖掉旧式三套餐优惠结果', async () => {
    vi.useFakeTimers();
    const value = {id: '21', task_type: 'plan_check', status: 'success', diagnostic_state: 'ready',
      diagnostic: {...diagnostic, primary: null, actions: [], issues: []},
      result_summary: {ok: true, current_plan_type: 'free', plan_check_countries: ['IN'],
        account_promotions: ['go', 'plus', 'team'].map(plan => ({country: 'IN', plan, kind: 'none'}))},
    } as OperationTask;
    const wrapper = mount(TaskTable, {attachTo: document.body, props: {items: [value], selected: new Set<string>(), loading: false, busy: false, error: ''}});
    try {
      const trigger = wrapper.get('button.tc-result-trigger');
      expect(trigger.text()).toContain('免费套餐');
      await trigger.trigger('pointerenter', {pointerType: 'mouse'});
      await vi.advanceTimersByTimeAsync(180); await flushPromises();
      const details = new DOMWrapper(document.body).get('.tc-result-popover');
      for (const text of ['IN', 'Go: 无优惠', 'Plus: 无优惠', 'Team（Business）: 无优惠']) expect(details.text()).toContain(text);
    } finally { wrapper.unmount(); }
  });

  it.each(['legacy', 'ready'])('普通注册成功在 %s 诊断下只显示成功且没有浮窗入口', state => {
    const value = {id: '22', task_type: 'registration', status: 'success', target_status: 'account_available',
      diagnostic_state: state, result_summary: {ok: true, message: '注册完成'},
      diagnostic: {...diagnostic, primary: null, issues: [], actions: [{...diagnostic.actions[0],
        submission: 'submitted', response: 'received', business_result: 'confirmed_success', local_result: 'saved'}]},
    } as OperationTask;
    const wrapper = mount(TaskTable, {props: {items: [value], selected: new Set<string>(), loading: false, busy: false, error: ''}});
    try {
      const cell = wrapper.get('td[data-label="结果 / 错误"]');
      expect(cell.text()).toBe('成功');
      expect(cell.find('button.tc-result-trigger').exists()).toBe(false);
      expect(cell.get('.list-cell').attributes('title')).toBe('');
    } finally { wrapper.unmount(); }
  });

  it('失败诊断与已取得的套餐结果同时显示，过期诊断不复述旧原因', async () => {
    vi.useFakeTimers();
    const value = {...task, task_type: 'plan_check', diagnostic_state: 'stale', error_message: '本次查询请求失败',
      result_summary: {current_plan_type: 'free', account_promotions: [{plan: 'plus', kind: 'free_trial',
        duration_num_periods: 1, duration_period: 'month', eligible: true}]},
    } as OperationTask;
    const wrapper = mount(TaskTable, {attachTo: document.body, props: {items: [value], selected: new Set<string>(), loading: false, busy: false, error: ''}});
    try {
      await wrapper.get('button.tc-result-trigger').trigger('pointerenter', {pointerType: 'mouse'});
      await vi.advanceTimersByTimeAsync(180); await flushPromises();
      const details = new DOMWrapper(document.body).get('.tc-result-popover');
      expect(details.text()).toContain('Plus: 免费 1个月');
      expect(details.text()).toContain('本次查询请求失败');
      expect(details.text()).not.toContain('历史激活未确认');
      expect(details.text()).not.toContain('本次未提交新配置');
    } finally { wrapper.unmount(); }
  });
});
