// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils';
import { nextTick } from 'vue';
import { expect, it, vi } from 'vitest';
import TaskCenter from './TaskCenter.vue';
import { tasksApi } from '../../api/tasks';

vi.mock('../../api/tasks', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../api/tasks')>()),
  tasksApi: { list: vi.fn() },
}));

it('显式刷新接口重新获取筛选统计而不重新请求批次导航', async () => {
  vi.mocked(tasksApi.list).mockResolvedValue({
    ok: true,
    items: [],
    total: 0,
    page: 1,
    page_size: 20,
    revision: 'empty',
  });
  const wrapper = mount(TaskCenter, { global: { stubs: { TaskDetail: true } } });
  try {
    wrapper.vm.setVisible(true);
    await flushPromises();
    await wrapper.vm.refresh();
    await flushPromises();
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ include_facets: 0 }),
      expect.any(AbortSignal),
    );
    await wrapper.vm.refresh({ metadata: true });
    await flushPromises();
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ include_facets: 1, include_batches: 0 }),
      expect.any(AbortSignal),
    );
  } finally {
    wrapper.unmount();
  }
});

it.each([false, true])('后台轮询保留列表与空状态，主动刷新仍显示反馈（有记录：%s）', async (populated) => {
  vi.useFakeTimers();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  const response = {
    ok: true as const,
    items: populated ? [{ id: 7, task_type: 'plan_check', status: 'success' }] : [],
    total: populated ? 40 : 0,
    page: 1,
    page_size: 20,
    revision: 'stable',
  };
  let finish!: (value: typeof response) => void;
  vi.mocked(tasksApi.list)
    .mockReset()
    .mockResolvedValueOnce(response)
    .mockImplementation(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
  const wrapper = mount(TaskCenter, { global: { stubs: { TaskDetail: true } } });
  try {
    wrapper.vm.setVisible(true);
    await vi.advanceTimersByTimeAsync(0);
    const before = wrapper.get('.tc-table tbody tr').element;
    if (populated) await wrapper.get('[aria-label="选择任务 #7"]').setValue(true);
    await vi.advanceTimersByTimeAsync(5000);
    expect(tasksApi.list).toHaveBeenCalledTimes(2);
    expect(wrapper.get('#btnRefreshTasksV2').text()).toBe('刷新');
    expect(wrapper.get('#btnRefreshTasksV2').attributes('disabled')).toBeUndefined();
    expect(wrapper.get('.tc-table tbody tr').element).toBe(before);
    expect(wrapper.find('.ui-spinner').exists()).toBe(false);
    if (populated) {
      expect(wrapper.get('[aria-label="选择任务 #7"]').element).toHaveProperty('checked', true);
      expect(wrapper.get('.list-pagination__next').attributes('disabled')).toBeUndefined();
    } else expect(wrapper.get('.ui-table-state').text()).toContain('没有匹配的任务');

    finish(response);
    await vi.advanceTimersByTimeAsync(0);
    const manual = wrapper.vm.refresh();
    await nextTick();
    expect(wrapper.get('#btnRefreshTasksV2').text()).toBe('刷新中…');
    expect(wrapper.get('#btnRefreshTasksV2').attributes('disabled')).toBeDefined();
    finish(response);
    await manual;
  } finally {
    wrapper.unmount();
    vi.useRealTimers();
  }
});

it('目标搜索仅等待250ms，后续页草稿保留页码与选择后一次提交', async () => {
  vi.useFakeTimers();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  vi.mocked(tasksApi.list)
    .mockReset()
    .mockResolvedValue({
      ok: true,
      items: [{ id: 7, task_type: 'plan_check', status: 'success' }],
      total: 80,
      page: 1,
      page_size: 20,
      revision: 'stable',
    });
  const wrapper = mount(TaskCenter, { global: { stubs: { TaskDetail: true } } });
  try {
    wrapper.vm.setVisible(true);
    await flushPromises();
    await wrapper.get('.list-pagination__next').trigger('click');
    await flushPromises();
    await wrapper.get('[aria-label="选择任务 #7"]').setValue(true);
    vi.mocked(tasksApi.list).mockClear();
    const input = wrapper.get<HTMLInputElement>('[aria-label="搜索任务目标"]');
    await input.setValue('  alpha  ');
    await vi.advanceTimersByTimeAsync(249);
    expect(tasksApi.list).not.toHaveBeenCalled();
    expect(wrapper.get('[aria-label="跳转页码"]').element).toHaveProperty('value', '2');
    expect(wrapper.get('[aria-label="选择任务 #7"]').element).toHaveProperty('checked', true);
    await vi.advanceTimersByTimeAsync(1);
    expect(input.element.value).toBe('alpha');
    expect(wrapper.get('[aria-label="跳转页码"]').element).toHaveProperty('value', '1');
    expect(wrapper.get('[aria-label="选择任务 #7"]').element).toHaveProperty('checked', false);
    expect(tasksApi.list).toHaveBeenCalledTimes(1);
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'alpha', page: 1 }),
      expect.any(AbortSignal),
    );
    await vi.advanceTimersByTimeAsync(510);
    expect(tasksApi.list).toHaveBeenCalledTimes(1);
  } finally {
    wrapper.unmount();
    vi.useRealTimers();
  }
});

it('Enter立即读取并取消草稿等待，Escape清空目标并恢复焦点且不复活旧输入', async () => {
  vi.useFakeTimers();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  vi.mocked(tasksApi.list)
    .mockReset()
    .mockResolvedValue({ ok: true, items: [], total: 0, page: 1, page_size: 20, revision: 'empty' });
  const wrapper = mount(TaskCenter, { attachTo: document.body, global: { stubs: { TaskDetail: true } } });
  try {
    wrapper.vm.setVisible(true);
    await flushPromises();
    vi.mocked(tasksApi.list).mockClear();
    const input = wrapper.get<HTMLInputElement>('[aria-label="搜索任务目标"]');
    await input.setValue('pending');
    await vi.advanceTimersByTimeAsync(100);
    await input.trigger('keydown', { key: 'Enter' });
    await flushPromises();
    expect(tasksApi.list).toHaveBeenCalledTimes(1);
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: 'pending' }),
      expect.any(AbortSignal),
    );
    await vi.advanceTimersByTimeAsync(510);
    expect(tasksApi.list).toHaveBeenCalledTimes(1);
    vi.mocked(tasksApi.list).mockClear();
    await input.setValue('discarded');
    await input.trigger('keydown', { key: 'Escape' });
    expect(input.element.value).toBe('');
    expect(document.activeElement).toBe(input.element);
    await vi.advanceTimersByTimeAsync(510);
    expect(tasksApi.list).toHaveBeenCalledTimes(1);
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({ target: '' }),
      expect.any(AbortSignal),
    );
  } finally {
    wrapper.unmount();
    vi.useRealTimers();
  }
});

it('外部筛选替换目标时取消待提交草稿，摘要清除只移除对应列', async () => {
  vi.useFakeTimers();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  vi.mocked(tasksApi.list)
    .mockReset()
    .mockResolvedValue({ ok: true, items: [], total: 0, page: 1, page_size: 20, revision: 'empty' });
  const wrapper = mount(TaskCenter, { global: { stubs: { TaskDetail: true } } });
  try {
    wrapper.vm.setVisible(true);
    await flushPromises();
    await wrapper.get('[aria-label="搜索任务目标"]').setValue('old-draft');
    await vi.advanceTimersByTimeAsync(100);
    await wrapper.vm.open({
      filters: {
        target: 'external',
        status: 'failed',
        team_id: '9007199254740993',
        created_from: '2026-11-01',
        created_to: '2026-11-13',
      },
    });
    await flushPromises();
    vi.mocked(tasksApi.list).mockClear();
    await vi.advanceTimersByTimeAsync(510);
    expect(tasksApi.list).not.toHaveBeenCalled();
    expect(wrapper.get('[aria-label="搜索任务目标"]').element).toHaveProperty('value', 'external');
    await wrapper.get('[aria-label="清除创建 / 完成筛选"]').trigger('click');
    await flushPromises();
    expect(tasksApi.list).toHaveBeenCalledTimes(1);
    expect(tasksApi.list).toHaveBeenLastCalledWith(
      expect.objectContaining({
        target: 'external',
        status: 'failed',
        team_id: '9007199254740993',
        created_from: '',
        created_to: '',
      }),
      expect.any(AbortSignal),
    );
  } finally {
    wrapper.unmount();
    vi.useRealTimers();
  }
});
