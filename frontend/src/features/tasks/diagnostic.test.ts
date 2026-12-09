// @vitest-environment jsdom
import {DOMWrapper, flushPromises, mount} from '@vue/test-utils';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import TaskTable from './TaskTable.vue';
import TaskFailure from './detail/TaskFailure.vue';
import {emptyFilters, type OperationTask} from '../../api/tasks';
import {filterColumns} from './filterDefinitions';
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
    const wrapper = mount(TaskTable, {attachTo: document.body, props: {items: [task], selected: new Set<string>(), loading: false, busy: false, error: ''}});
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
  it('过期诊断不再显示过期位置或确定原因', () => {
    const wrapper = mount(TaskTable, {props: {items: [{...task, diagnostic_state: 'stale', diagnostic: null}], selected: new Set<string>(), loading: false, busy: false, error: ''}});
    expect(wrapper.text()).toContain('诊断已过期');
    expect(wrapper.text()).not.toContain('失败于 分配网络');
    wrapper.unmount();
  });
  it('失败步骤与当前步骤、原因类别和原因码各自有筛选', () => {
    const filters = emptyFilters();
    for (const field of ['failure_step', 'reason_category', 'reason_code', 'diagnostic_state']) {
      expect(filters).toHaveProperty(field, '');
      expect(filterColumns.some(column => column.fields.includes(field as never))).toBe(true);
    }
  });
});
