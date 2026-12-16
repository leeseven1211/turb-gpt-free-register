// @vitest-environment jsdom
import { DOMWrapper, flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import TaskCenter from './TaskCenter.vue';
import TaskFilters from './TaskFilters.vue';
import TaskFilterFields from './TaskFilterFields.vue';
import { filterColumns } from './filterDefinitions';
import { teamTaskTypeLabels } from './presentation';
import { emptyFilters, tasksApi } from '../../api/tasks';
import { BulkMutationPendingError } from '../../api/bulkMutations';
import { resetDialogStateForTests } from '../../shared/dialogService';
vi.mock('../../api/tasks', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../api/tasks')>()),
  tasksApi: { list: vi.fn(), action: vi.fn(), bulk: vi.fn() },
}));
const wrappers: ReturnType<typeof mount>[] = [];
beforeEach(() => {
  vi.useFakeTimers();
  vi.mocked(tasksApi.list).mockReset();
  vi.mocked(tasksApi.action).mockReset();
  vi.mocked(tasksApi.bulk).mockReset();
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  vi.mocked(tasksApi.list).mockResolvedValue({
    ok: true,
    items: [
      { id: 1, task_type: 'plan_check', status: 'failed', next_actions: [{ action: 'retry' }] },
      { id: 2, task_type: 'plan_check', status: 'running', source_system: 'native_operations' },
    ],
    total: 2,
    page: 1,
    page_size: 20,
    revision: 'r1',
  });
  vi.mocked(tasksApi.action).mockResolvedValue({ ok: true });
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
});
afterEach(() => {
  resetDialogStateForTests();
  wrappers.forEach((wrapper) => wrapper.unmount());
  wrappers.length = 0;
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});
describe('任务中心组件', () => {
  it('停止与取消筛选文案可区分，提交仍是各自原始单值', async () => {
    const wrapper = mount(TaskFilterFields, {
      props: {
        column: filterColumns.find((column) => column.key === 'status')!,
        modelValue: emptyFilters(),
        facets: {
          status: [
            { value: 'stopping', label: '停止中', count: 2 },
            { value: 'cancelling', label: '停止中', count: 3 },
          ],
        },
      },
    });
    wrappers.push(wrapper);
    for (const [value, text] of [
      ['stopping', '请求停止'],
      ['cancelling', '请求取消'],
    ]) {
      const option = wrapper.get<HTMLInputElement>(`input[value="${value}"]`);
      expect(option.element.closest('label')?.textContent).toContain(text);
      await option.setValue(true);
      expect(wrapper.emitted('update:modelValue')?.at(-1)?.[0]).toEqual({ ...emptyFilters(), status: value });
    }
  });
  it('跨页打开合并筛选后只发一次首屏请求', async () => {
    const wrapper = mount(TaskCenter, { global: { stubs: { TaskDetail: true } } });
    wrappers.push(wrapper);
    wrapper.vm.setVisible(true);
    await wrapper.vm.open({ filters: { type: 'token_refresh', target: 'demo@example.test' } });
    await flushPromises();
    await vi.advanceTimersByTimeAsync(300);
    expect(tasksApi.list).toHaveBeenCalledTimes(1);
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ type: 'token_refresh', target: 'demo@example.test' }),
      expect.any(AbortSignal),
    );
    expect(wrapper.findAll('button').some((button) => button.text().includes('原因筛选'))).toBe(false);
  });
  it('单条重跑直接调用原接口，选择后只允许符合资格的批量操作', async () => {
    const confirm = vi.fn().mockResolvedValue(true);
    const notify = vi.fn();
    const wrapper = mount(TaskCenter, {
      props: { notify, confirm },
      global: { stubs: { TaskDetail: true } },
    });
    wrappers.push(wrapper);
    wrapper.vm.setVisible(true);
    await flushPromises();
    await wrapper.get('input[aria-label="选择任务 #1"]').setValue(true);
    expect(wrapper.text()).toContain('已选 1 项');
    const retry = wrapper.findAll('button').find((button) => button.text() === '重跑')!;
    await retry.trigger('click');
    await flushPromises();
    expect(tasksApi.action).toHaveBeenCalledWith(1, 'retry');
    expect(confirm).not.toHaveBeenCalled();
    expect(notify).toHaveBeenCalledWith('任务已重新入队');
    expect(wrapper.find('.tc-feedback').exists()).toBe(false);
  });
  it('外部组合类型分别回显，跨分类勾选只在应用时查询一次并保留其他条件', async () => {
    const wrapper = mount(TaskCenter, { attachTo: document.body, global: { stubs: { TaskDetail: true } } });
    wrappers.push(wrapper);
    wrapper.vm.setVisible(true);
    await wrapper.vm.open({ filters: { type: 'password_setup,twofa_setup', result: '超时' } });
    await flushPromises();
    const trigger = wrapper.get('thead button[aria-label="筛选类型"]');
    expect(trigger.classes()).toContain('is-active');
    expect(wrapper.get('thead button[aria-label="筛选结果 / 错误"]').classes()).toContain('is-active');
    await trigger.trigger('click');
    await flushPromises();
    expect(trigger.attributes('aria-expanded')).toBe('true');
    const popover = new DOMWrapper(document.body).get('.tc-filter-popover');
    const option = (value: string) =>
      popover.get<HTMLInputElement>(`input[type="checkbox"][value="${value}"]`);
    expect(option('password_setup').element.checked).toBe(true);
    expect(option('twofa_setup').element.checked).toBe(true);
    vi.mocked(tasksApi.list).mockClear();
    await option('twofa_setup').setValue(false);
    await popover
      .findAll('button')
      .find((button) => button.text() === 'Team 管理')!
      .trigger('click');
    await option('team_invite').setValue(true);
    expect(trigger.attributes('aria-expanded')).toBe('true');
    expect(tasksApi.list).not.toHaveBeenCalled();
    await popover.get('form').trigger('submit');
    await flushPromises();
    expect(trigger.attributes('aria-expanded')).toBe('false');
    expect(tasksApi.list).toHaveBeenCalledTimes(1);
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ type: 'password_setup,team_invite', result: '超时' }),
      expect.any(AbortSignal),
    );
    expect(wrapper.get('[aria-label="清除类型筛选"]').text()).toContain('补密码、Team 发送邀请');
  });
  it('统计刷新后保留未应用的扩展类型，并允许取消选择', async () => {
    const filters = { ...emptyFilters(), type: 'previous_type' };
    const wrapper = mount(TaskFilterFields, {
      props: {
        column: filterColumns.find((column) => column.key === 'type')!,
        modelValue: filters,
        facets: { task_type: [{ value: 'new_type', count: 1 }] },
      },
    });
    wrappers.push(wrapper);
    const option = (value: string) => wrapper.get<HTMLInputElement>(`input[value="${value}"]`);
    await option('previous_type').setValue(false);
    await option('new_type').setValue(true);
    await wrapper.setProps({ facets: {} });
    expect(option('previous_type').element.checked).toBe(false);
    expect(option('new_type').element.checked).toBe(true);
    await option('new_type').setValue(false);
    await wrapper.get('form').trigger('submit');
    expect(wrapper.emitted('update:modelValue')?.at(-1)).toEqual([{ ...filters, type: '' }]);
  });
  it('整组多选后摘要显示数量，关闭未应用的清空操作保留原条件', async () => {
    const wrapper = mount(TaskCenter, { attachTo: document.body, global: { stubs: { TaskDetail: true } } });
    wrappers.push(wrapper);
    wrapper.vm.setVisible(true);
    await flushPromises();
    const trigger = wrapper.get('thead button[aria-label="筛选类型"]');
    const page = new DOMWrapper(document.body);
    await trigger.trigger('click');
    await flushPromises();
    const clickButton = (text: string) =>
      page
        .findAll('.tc-type-filter button')
        .find((button) => button.text() === text)!
        .trigger('click');
    await clickButton('Team 管理');
    await clickButton('全选本组');
    await page.get('.tc-type-filter').trigger('submit');
    await flushPromises();
    const teamCount = Object.keys(teamTaskTypeLabels).length;
    const chip = wrapper.get('[aria-label="清除类型筛选"]');
    expect(chip.text()).toContain(`已选 ${teamCount} 种`);
    expect(chip.attributes('title')).toContain('Team 发送邀请');
    await trigger.trigger('click');
    await flushPromises();
    await clickButton('清空选择');
    await page.get('button[aria-label="关闭类型筛选"]').trigger('click');
    await flushPromises();
    expect(chip.text()).toContain(`已选 ${teamCount} 种`);
    await trigger.trigger('click');
    await flushPromises();
    expect(page.findAll('.tc-type-filter input:checked')).toHaveLength(teamCount);
    await clickButton('清空选择');
    await page.get('.tc-type-filter').trigger('submit');
    await flushPromises();
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ type: '' }),
      expect.any(AbortSignal),
    );
    expect(wrapper.find('[aria-label="清除类型筛选"]').exists()).toBe(false);
  });
  it('表头执行状态按原 status 字段筛选，并从后续页回到第一页', async () => {
    vi.mocked(tasksApi.list).mockImplementation(async (query) => ({
      ok: true,
      items: [],
      total: 45,
      page: query.page,
      page_size: 20,
      revision: 'r1',
    }));
    const wrapper = mount(TaskCenter, { attachTo: document.body, global: { stubs: { TaskDetail: true } } });
    wrappers.push(wrapper);
    wrapper.vm.setVisible(true);
    await flushPromises();
    await wrapper
      .findAll('button')
      .find((button) => button.text() === '下一页')!
      .trigger('click');
    await flushPromises();
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 2 }),
      expect.any(AbortSignal),
    );
    const trigger = wrapper.get('thead button[aria-label="筛选执行状态"]');
    await trigger.trigger('click');
    await flushPromises();
    await new DOMWrapper(document.body)
      .get<HTMLInputElement>('.tc-filter-popover input[value="failed"]')
      .setValue(true);
    await flushPromises();
    await vi.advanceTimersByTimeAsync(300);
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ status: 'failed', page: 1, include_facets: 1 }),
      expect.any(AbortSignal),
    );
    // 方向键产生 change 时继续浏览选项，明确点击才收起菜单。
    expect(trigger.attributes('aria-expanded')).toBe('true');
    new DOMWrapper(document.body)
      .get('input[type="radio"][value="failed"]')
      .element.dispatchEvent(new MouseEvent('click', { detail: 1, bubbles: true }));
    await flushPromises();
    expect(trigger.attributes('aria-expanded')).toBe('false');
    expect(trigger.classes()).toContain('is-active');
  });
  it('手机筛选使用受控菜单，清除日期同时移除起止值并保留目标', async () => {
    const filters = {
      ...emptyFilters(),
      target: 'demo@example.test',
      created_from: '2026-11-01',
      created_to: '2026-11-13',
    };
    const wrapper = mount(TaskFilters, {
      attachTo: document.body,
      props: { modelValue: filters, facets: {}, open: true },
    });
    wrappers.push(wrapper);
    await flushPromises();
    const page = new DOMWrapper(document.body);
    await page.get('.tc-filter-column-picker select').setValue('created');
    expect(
      page
        .findAll<HTMLInputElement>('.tc-filter-popover input[type="date"]')
        .map((input) => input.element.value),
    ).toEqual(['2026-11-01', '2026-11-13']);
    await page
      .findAll('.tc-filter-popover button')
      .find((button) => button.text() === '清除此列')!
      .trigger('click');
    expect(wrapper.emitted('update:modelValue')?.at(-1)?.[0]).toEqual({
      ...filters,
      created_from: '',
      created_to: '',
    });
    expect(wrapper.emitted('update:open')?.at(-1)).toEqual([false]);
  });
});

it('批量删除只提交非活动选择，保留跳过原因并支持关闭，单条删除使用既有确认', async () => {
  const confirm = vi.fn().mockResolvedValue(true);
  const notify = vi.fn();
  vi.mocked(tasksApi.bulk).mockResolvedValue({
    ok: true,
    accepted_count: 0,
    skipped: [{ task_id: 1, error: '任务状态已变化' }],
    skipped_count: 1,
  });
  const wrapper = mount(TaskCenter, { props: { notify, confirm }, global: { stubs: { TaskDetail: true } } });
  wrappers.push(wrapper);
  wrapper.vm.setVisible(true);
  await flushPromises();
  await wrapper.get('input[aria-label="全选当前页任务"]').setValue(true);
  await wrapper
    .findAll('.tc-bulk-actions button')
    .find((button) => button.text().startsWith('删除'))!
    .trigger('click');
  await flushPromises();
  expect(tasksApi.bulk).toHaveBeenCalledWith('delete', [1]);
  expect(notify).toHaveBeenCalledWith('已删除 0 个，跳过 1 个');
  expect(wrapper.get('.tc-feedback summary').text()).toBe('查看跳过原因');
  expect(wrapper.get('.tc-feedback').text()).toContain('任务状态已变化');
  await wrapper.get('.tc-feedback-dismiss').trigger('click');
  expect(wrapper.find('.tc-feedback').exists()).toBe(false);
  await wrapper
    .findAll('.tc-row-actions button')
    .find((button) => button.text() === '删除')!
    .trigger('click');
  await flushPromises();
  expect(tasksApi.action).toHaveBeenCalledWith(1, 'delete');
  expect(confirm).toHaveBeenCalledTimes(2);
  expect(notify).toHaveBeenLastCalledWith('任务已删除');
});

it('批量取消按实际回执区分已取消与取消中，并保留跳过和运行中选择', async () => {
  const confirm = vi.fn().mockResolvedValue(true);
  const notify = vi.fn();
  const items = [11, 12, 13, 14].map((id) => ({
    id,
    task_type: 'token_refresh',
    status: id === 14 ? 'running' : 'queued',
    source_system: 'native_operations',
  }));
  vi.mocked(tasksApi.list).mockResolvedValue({
    ok: true,
    items,
    total: 4,
    page: 1,
    page_size: 20,
    revision: 'cancel-before',
  });
  vi.mocked(tasksApi.bulk).mockResolvedValue({
    ok: true,
    accepted_count: 2,
    skipped_count: 1,
    accepted: [
      { task_id: 11, state: 'cancelled' },
      { task_id: 12, state: 'cancelling' },
    ],
    skipped: [{ task_id: 13, error: '任务状态已变化，请刷新后重试' }],
  });
  const wrapper = mount(TaskCenter, { props: { notify, confirm }, global: { stubs: { TaskDetail: true } } });
  wrappers.push(wrapper);
  wrapper.vm.setVisible(true);
  await flushPromises();
  await wrapper.get('input[aria-label="全选当前页任务"]').setValue(true);
  await wrapper
    .findAll('.tc-bulk-actions button')
    .find((button) => button.text().startsWith('取消排队'))!
    .trigger('click');
  await flushPromises();
  expect(tasksApi.bulk).toHaveBeenCalledWith('cancel', [11, 12, 13]);
  expect(notify).toHaveBeenCalledWith('已取消 1 个，取消中 1 个，跳过 1 个');
  expect(wrapper.get('.tc-feedback').text()).toContain('#13：任务状态已变化，请刷新后重试');
  const checked = wrapper
    .findAll<HTMLInputElement>('tbody input[type="checkbox"]')
    .filter((input) => input.element.checked);
  expect(checked.map((input) => input.attributes('aria-label'))).toEqual(['选择任务 #13', '选择任务 #14']);
});

it('批量终止按实际回执只清除成功选择，查询未确认时通知保留命令提示，列表错误仍内联显示重试', async () => {
  const confirm = vi.fn().mockResolvedValue(true);
  const notify = vi.fn();
  const items = [21, 22].map((id) => ({
    id,
    task_type: 'plan_check',
    status: 'running',
    source_system: 'native_operations',
  }));
  vi.mocked(tasksApi.list).mockResolvedValue({
    ok: true,
    items,
    total: 2,
    page: 1,
    page_size: 20,
    revision: 'terminate',
  });
  vi.mocked(tasksApi.bulk)
    .mockResolvedValueOnce({
      ok: true,
      accepted_count: 1,
      accepted: [{ task_id: 21, state: 'stopped' }],
      skipped: [{ task_id: 22, error: '原执行已变化' }],
      skipped_count: 1,
    })
    .mockRejectedValueOnce(
      new BulkMutationPendingError('9007199254740993', { accepted: true, command_id: '9007199254740993' }),
    );
  const wrapper = mount(TaskCenter, { props: { notify, confirm }, global: { stubs: { TaskDetail: true } } });
  wrappers.push(wrapper);
  wrapper.vm.setVisible(true);
  await flushPromises();
  await wrapper.get('input[aria-label="全选当前页任务"]').setValue(true);
  const terminate = () =>
    wrapper.findAll('.tc-bulk-actions button').find((button) => button.text().startsWith('终止运行'))!;
  await terminate().trigger('click');
  await flushPromises();
  expect(notify).toHaveBeenCalledWith('已终止运行 1 个，跳过 1 个');
  expect(wrapper.get('.tc-feedback').text()).toContain('#22：原执行已变化');
  expect(
    wrapper
      .findAll<HTMLInputElement>('tbody input[type="checkbox"]')
      .filter((input) => input.element.checked)
      .map((input) => input.attributes('aria-label')),
  ).toEqual(['选择任务 #22']);
  await terminate().trigger('click');
  await flushPromises();
  expect(notify).toHaveBeenLastCalledWith(expect.stringContaining('9007199254740993'));
  expect(notify.mock.calls.at(-1)?.[0]).not.toContain('终止运行失败');
  expect(wrapper.find('.tc-feedback').exists()).toBe(false);
  expect(wrapper.get<HTMLInputElement>('tbody input[aria-label="选择任务 #22"]').element.checked).toBe(true);

  vi.mocked(tasksApi.list).mockRejectedValueOnce(new Error('列表刷新异常'));
  await wrapper.vm.refresh();
  await flushPromises();
  expect(wrapper.get('.tc-feedback').text()).toContain('列表刷新异常');
  expect(wrapper.get('.tc-feedback button').text()).toBe('重试');
});

it('批量终止包含运行中的修改密码任务，排除排队项和注册来源', async () => {
  const items = [
    { id: 31, task_type: 'plan_check', status: 'running', source_system: 'native_operations' },
    { id: 32, task_type: 'password_change', status: 'running', source_system: 'webui_runtime' },
    { id: 33, task_type: 'password_change', status: 'queued', source_system: 'webui_runtime' },
    { id: 34, task_type: 'registration_resume', status: 'running', source_system: 'webui_runtime' },
  ];
  vi.mocked(tasksApi.list).mockResolvedValue({
    ok: true,
    items,
    total: 4,
    page: 1,
    page_size: 20,
    revision: 'runtime-terminate',
  });
  vi.mocked(tasksApi.bulk).mockResolvedValue({
    ok: true,
    accepted_count: 2,
    accepted: [
      { task_id: 31, state: 'stopped' },
      { task_id: 32, state: 'stopped' },
    ],
  });
  const wrapper = mount(TaskCenter, { global: { stubs: { TaskDetail: true } } });
  wrappers.push(wrapper);
  wrapper.vm.setVisible(true);
  await flushPromises();
  await wrapper.get('input[aria-label="全选当前页任务"]').setValue(true);
  const button = wrapper
    .findAll('.tc-bulk-actions button')
    .find((button) => button.text().startsWith('终止运行'))!;
  expect(button.text()).toContain('（2）');
  await button.trigger('click');
  await flushPromises();
  document.body
    .querySelector<HTMLFormElement>('[data-app-confirm-dialog] form')
    ?.dispatchEvent(new Event('submit', { cancelable: true }));
  await flushPromises();
  expect(tasksApi.bulk).toHaveBeenCalledWith(
    'terminate',
    [31, 32],
    expect.objectContaining({ onAccepted: expect.any(Function) }),
  );
  expect(
    wrapper
      .findAll<HTMLInputElement>('tbody input[type="checkbox"]')
      .filter((input) => input.element.checked)
      .map((input) => input.attributes('aria-label')),
  ).toEqual(['选择任务 #33', '选择任务 #34']);
});
