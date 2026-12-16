import { DOMWrapper, flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { BulkDetailDependencies, BulkNavigation } from './contracts';
import BulkDetail from './BulkDetail.vue';
const wrappers: ReturnType<typeof mount>[] = [];
const originalShowModal = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, 'showModal');
const originalClose = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, 'close');
beforeEach(() => {
  Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
    configurable: true,
    value: function (this: HTMLDialogElement) {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value: function (this: HTMLDialogElement) {
      this.open = false;
    },
  });
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
});
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  document.body.innerHTML = '';
  if (originalShowModal) Object.defineProperty(HTMLDialogElement.prototype, 'showModal', originalShowModal);
  else Reflect.deleteProperty(HTMLDialogElement.prototype, 'showModal');
  if (originalClose) Object.defineProperty(HTMLDialogElement.prototype, 'close', originalClose);
  else Reflect.deleteProperty(HTMLDialogElement.prototype, 'close');
});
function fixture(
  view: BulkNavigation['view'] = 'detail',
  visible?: boolean,
  initial: Partial<BulkNavigation> = {},
) {
  const request = vi.fn(
    async <T>(path: string): Promise<T> =>
      (path.includes('/report?')
        ? { operation_key: 'plan_check', phase: 'running', totals: { accounts: 11 } }
        : path.includes('/targets?')
          ? {
              items: [{ canonical_target_id: '6', account_id: '7', email: 'test@example.test' }],
              page: { has_more: false, next_cursor: null, page_size: 50 },
            }
          : {
              id: '9007199254740993',
              name: '批次甲',
              operation_key: 'plan_check',
              summary_revision: 7,
              target_count: 11,
              summary: { failed: 11 },
              control: { state: 'active', revision: 5 },
              selection_summary: { query: { status: ['active'] } },
              rounds_head: [{ id: '9007199254740994', round_no: 1, state: 'completed' }],
            }) as T,
  );
  const submit = vi.fn(async <T>(): Promise<T> => ({ id: '9007199254740998', state: 'preparing' }) as T);
  const callbacks = {
    navigate: vi.fn(),
    updateNavigation: vi.fn(),
    notify: vi.fn(),
    formatDateTime: String,
    openTask: vi.fn(),
    copyBatch: vi.fn(),
  };
  const deps = {
    api: { request },
    intents: { submit, pending: () => [], recover: vi.fn() },
    callbacks,
    now: () => 100000,
  } as BulkDetailDependencies;
  const wrapper = mount(BulkDetail, {
    attachTo: document.body,
    props: {
      navigation: { tab: 'bulk', view, batch_id: '9007199254740993', ...initial },
      deps,
      ...(visible === undefined ? {} : { visible }),
    },
  });
  wrappers.push(wrapper);
  return { wrapper, request, submit, callbacks };
}
describe('真实批次详情组件', () => {
  it('按范围选择全部未成功后，重跑勾选仍只提交一个勾选目标', async () => {
    const h = fixture();
    await flushPromises();
    await h.wrapper.get('select[aria-label="重跑范围"]').setValue('unsuccessful');
    await h.wrapper.get('[data-bulk-target="6"]').setValue(true);
    await h.wrapper.get('[data-bulk-action="retry-selected"]').trigger('click');
    await flushPromises();
    expect(h.submit).toHaveBeenCalledTimes(1);
    expect(h.submit).toHaveBeenCalledWith(
      'retry:9007199254740993',
      '/batches/9007199254740993/rounds',
      expect.objectContaining({
        selection: { kind: 'targets', target_ids: ['6'] },
        source: expect.objectContaining({ observed_target_count: 1 }),
      }),
    );
    expect(document.querySelector('[role="alertdialog"]')).toBeNull();
  });
  it('确认取消/提交只有一个写入，原焦点返回；scope切换关闭旧确认', async () => {
    const h = fixture();
    await flushPromises();
    const button = h.wrapper.get('[data-bulk-action="retry"]');
    (button.element as HTMLElement).focus();
    await button.trigger('click');
    await flushPromises();
    expect(document.querySelector('[role="alertdialog"]')?.textContent).toContain('11 个账号');
    (document.querySelector('[data-confirm-cancel]') as HTMLElement).click();
    await flushPromises();
    expect(h.submit).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(button.element);
    await button.trigger('click');
    await flushPromises();
    (document.querySelector('[data-confirm-submit]') as HTMLElement).click();
    await flushPromises();
    expect(h.submit).toHaveBeenCalledTimes(1);
    await h.wrapper.get('[data-bulk-action="stop"]').trigger('click');
    await flushPromises();
    expect(document.querySelector('[role="alertdialog"]')).not.toBeNull();
    await h.wrapper.setProps({ navigation: { tab: 'bulk', view: 'detail', batch_id: '42' } });
    await flushPromises();
    expect(document.querySelector('[role="alertdialog"]')).toBeNull();
    expect(h.submit).toHaveBeenCalledTimes(1);
  });
  it('报告入口焦点、复制语义、目标刷新不打断checkbox', async () => {
    const h = fixture();
    await flushPromises();
    const vm = h.wrapper.vm as unknown as {
      refresh(force?: boolean): Promise<void>;
      showReport(): Promise<void>;
    };
    expect(document.querySelector('[data-bulk-report-dialog][open]')).toBeNull();
    const reportButton = h.wrapper.get('[data-bulk-action="view-report"]');
    (reportButton.element as HTMLElement).focus();
    await reportButton.trigger('click');
    await flushPromises();
    expect(document.querySelector('[data-bulk-report-dialog][open]')).toBeNull();
    expect(h.wrapper.get('.bulk-report-inline [data-bulk-plan-report]').isVisible()).toBe(true);
    expect(h.wrapper.find('.bulk-results-card').isVisible()).toBe(false);
    await h.wrapper.get('[data-bulk-action="view-targets"]').trigger('click');
    await flushPromises();
    expect(h.wrapper.find('.bulk-report-inline').exists()).toBe(false);
    expect(h.wrapper.get('.bulk-results-card').isVisible()).toBe(true);
    expect(h.wrapper.get('.bulk-summary-grid').isVisible()).toBe(true);
    const checkbox = h.wrapper.get('[data-bulk-target]');
    (checkbox.element as HTMLElement).focus();
    await vm.refresh(true);
    expect(document.activeElement).toBe(checkbox.element);
    await h.wrapper.get('[data-bulk-action="copy-targets"]').trigger('click');
    expect(h.callbacks.copyBatch).toHaveBeenLastCalledWith(
      { status: ['active'] },
      { kind: 'batch_targets', batch_id: '9007199254740993', selection: { kind: 'all' } },
      'plan_check',
    );
    await h.wrapper.get('[data-bulk-action="copy-query"]').trigger('click');
    expect(h.callbacks.copyBatch).toHaveBeenLastCalledWith({ status: ['active'] }, null, 'plan_check');
  });
  it('常驻但隐藏slice不发请求，visible恢复只由refresh推进', async () => {
    const h = fixture('list');
    await flushPromises();
    expect(h.request).not.toHaveBeenCalled();
    const vm = h.wrapper.vm as unknown as {
      setVisible(value: boolean): void;
      refresh(force?: boolean): Promise<void>;
      needsRefresh: boolean;
    };
    await h.wrapper.setProps({ navigation: { tab: 'bulk', view: 'detail', batch_id: '9007199254740993' } });
    vm.setVisible(true);
    await vm.refresh();
    expect(h.request).toHaveBeenCalled();
    vm.setVisible(false);
    const calls = h.request.mock.calls.length;
    await vm.refresh(true);
    expect(h.request).toHaveBeenCalledTimes(calls);
    expect(vm.needsRefresh).toBe(false);
  });
  it('初始URL在detail但Shell隐藏时不读，props恢复只等Shell刷新', async () => {
    const h = fixture('detail', false);
    await flushPromises();
    expect(h.request).not.toHaveBeenCalled();
    await h.wrapper.setProps({ visible: true });
    await flushPromises();
    expect(h.request).not.toHaveBeenCalled();
    await (h.wrapper.vm as unknown as { refresh(): Promise<void> }).refresh();
    expect(h.request).toHaveBeenCalledTimes(2);
  });
  it('结果列筛选与数量同栏条件清除复用真实查询并重置游标', async () => {
    const h = fixture('detail', undefined, { cursor: 'opaque.direct' });
    await flushPromises();
    await h.wrapper.get('thead button[aria-label="筛选结果状态"]').trigger('click');
    await flushPromises();
    const body = new DOMWrapper(document.body);
    await body.get('input[type="radio"][value="failed"]').setValue(true);
    await flushPromises();
    expect(h.callbacks.updateNavigation).toHaveBeenLastCalledWith({ result_state: 'failed', cursor: '' });
    const targetPath = h.request.mock.calls
      .map((call) => call[0])
      .filter((path) => path.includes('/targets?'))
      .at(-1)!;
    const query = new URL(targetPath, 'http://local').searchParams;
    expect(query.get('state[]')).toBe('failed');
    expect(query.has('cursor')).toBe(false);
    const countRow = h.wrapper.get('[data-bulk-target-count-row]');
    expect(countRow.text()).toContain('共 11 个账号');
    expect(countRow.get('.list-filter-summary').text()).toContain('失败');
    await countRow.get('.list-filter-summary button').trigger('click');
    await flushPromises();
    expect(h.callbacks.updateNavigation).toHaveBeenLastCalledWith({ result_state: '', cursor: '' });
    expect(
      new URL(
        h.request.mock.calls
          .map((call) => call[0])
          .filter((path) => path.includes('/targets?'))
          .at(-1)!,
        'http://local',
      ).searchParams.has('state[]'),
    ).toBe(false);
    expect(h.wrapper.find('.list-filter-summary').exists()).toBe(false);
    expect(h.submit).not.toHaveBeenCalled();
  });
  it('零匹配时仍可通过结果列表头清除筛选', async () => {
    const h = fixture('detail', undefined, { result_state: 'failed' });
    await flushPromises();
    h.request.mockImplementation(
      async <T>(path: string): Promise<T> =>
        (path.includes('/targets?')
          ? { items: [], page: { has_more: false, next_cursor: null, page_size: 50 } }
          : {
              id: '9007199254740993',
              target_count: 11,
              summary: { failed: 0 },
              control: { state: 'ended' },
            }) as T,
    );
    await (h.wrapper.vm as unknown as { refresh(force?: boolean): Promise<void> }).refresh(true);
    await flushPromises();
    expect(h.wrapper.find('[data-bulk-target]').exists()).toBe(false);
    await h.wrapper.get('thead button[aria-label="筛选结果状态"]').trigger('click');
    await flushPromises();
    await new DOMWrapper(document.body).get('input[type="radio"][value=""]').setValue(true);
    await flushPromises();
    expect(h.callbacks.updateNavigation).toHaveBeenLastCalledWith({ result_state: '', cursor: '' });
    expect(h.submit).not.toHaveBeenCalled();
  });
  it('控制操作失败时通过通知提示，不在明细区渲染内联红条', async () => {
    const h = fixture();
    await flushPromises();
    h.submit.mockRejectedValueOnce(new Error('控制请求被拒绝'));
    await h.wrapper.get('[data-bulk-action="pause"]').trigger('click');
    await flushPromises();
    expect(h.callbacks.notify).toHaveBeenLastCalledWith(expect.stringContaining('控制请求被拒绝'));
    expect(h.wrapper.find('.bulk-results-card [role="alert"]').exists()).toBe(false);
  });
  it('账号搜索发送 q 并重置游标与勾选，总览卡片点击可切换结果筛选', async () => {
    const h = fixture('detail', undefined, { cursor: 'opaque.cursor' });
    await flushPromises();
    await h.wrapper.get('[data-bulk-target="6"]').setValue(true);
    const search = h.wrapper.get<HTMLInputElement>('[data-bulk-target-search]');
    await search.setValue('alice@example.test');
    await search.trigger('keydown.enter');
    await flushPromises();
    const lastTargetsUrl = new URL(
      h.request.mock.calls
        .map((call) => call[0])
        .filter((path) => path.includes('/targets?'))
        .at(-1)!,
      'http://local',
    );
    expect(lastTargetsUrl.searchParams.get('q')).toBe('alice@example.test');
    expect(lastTargetsUrl.searchParams.has('cursor')).toBe(false);
    expect(h.wrapper.get('[data-bulk-target-count-row]').text()).toContain('搜索：alice@example.test');
    await h.wrapper.get('[data-bulk-summary-filter="failed"]').trigger('click');
    await flushPromises();
    expect(h.callbacks.updateNavigation).toHaveBeenLastCalledWith({ result_state: 'failed', cursor: '' });
    await h.wrapper.get('[data-bulk-summary-filter=""]').trigger('click');
    await flushPromises();
    expect(h.callbacks.updateNavigation).toHaveBeenLastCalledWith({ result_state: '', cursor: '' });
  });
});
