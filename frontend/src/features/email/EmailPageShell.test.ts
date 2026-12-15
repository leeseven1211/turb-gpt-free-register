import { DOMWrapper, flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import EmailPageShell from './EmailPageShell.vue';
import { deferred, fixture } from '../../../tests/support/email/testSupport';
const wrappers: ReturnType<typeof mount>[] = [];
beforeEach(() => {
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  localStorage.clear();
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  vi.stubGlobal('scrollTo', vi.fn());
  Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
    configurable: true,
    value: function () {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value: function () {
      this.open = false;
    },
  });
});
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  localStorage.clear();
  vi.unstubAllGlobals();
});
async function page(view = 'list', configure?: (context: ReturnType<typeof fixture>) => void) {
  const f = fixture();
  f.handlers.set('/api/outlook', () => ({
    items: [
      {
        id: 9,
        source: 'outlook',
        email: 'resource@example.test',
        status: 'used',
        usage_state: 'bound',
        registered_account_id: 12,
        created_at: '2026-11-16T12:00:00Z',
        resource_meta: { password: true, client_id: true, refresh_token: true },
        note: '完整的错误原因会超过十个Unicode字符必须保留详情',
      },
    ],
    total: 45,
    facets: { source: [{ value: 'outlook', count: 45 }], status: [{ value: 'used', count: 45 }] },
  }));
  configure?.(f);
  const w = mount(EmailPageShell, {
    attachTo: document.body,
    props: { api: f.api, deps: f.deps, initialView: view, initialVisible: true },
  });
  wrappers.push(w);
  await flushPromises();
  return { w, ...f };
}
describe('complete email page owner', () => {
  it('renders ownership states, old-address account context, usage filters, and delete refusal receipt', async () => {
    const { w, calls, deps } = await page('list', (f) => {
      f.handlers.set('/api/outlook', () => ({
        items: [
          {
            id: 9,
            source: 'outlook',
            email: 'bound@example.test',
            status: 'used',
            usage_state: 'bound',
            registered_account_id: 12,
          },
          {
            id: 10,
            source: 'outlook',
            email: 'replaced@example.test',
            status: 'replaced',
            usage_state: 'replaced',
            registered_account_id: 42,
            usage_detail: '这是换绑前的旧地址',
          },
          {
            id: 11,
            source: 'outlook',
            email: 'deleted@example.test',
            status: 'used',
            usage_state: 'account_deleted',
            usage_detail: '历史账号已删除',
          },
          {
            id: 12,
            source: 'outlook',
            email: 'unbound@example.test',
            status: 'used',
            usage_state: 'registered_unbound',
            usage_detail: '历史注册无本地账号',
          },
        ],
        total: 4,
        facets: {
          source: [{ value: 'outlook', count: 4 }],
          status: [
            { value: 'used', count: 3 },
            { value: 'replaced', count: 1 },
          ],
        },
      }));
      f.handlers.set('/api/outlook/delete', () => ({ deleted: false, reason: '存在本地址账号，已跳过删除' }));
    });
    expect(w.text()).toContain('历史账号已删除');
    expect(w.text()).toContain('历史注册无本地账号');
    expect(w.text()).toContain('旧址关联');
    expect(w.text()).toContain('账号 #42');
    const usageDetails = w.find('[data-email-usage-detail="replaced"]');
    expect(usageDetails.exists()).toBe(true);
    await usageDetails.trigger('click');
    expect(w.find('[data-email-usage-detail="replaced"] .list-result-details').text()).toContain(
      '这是换绑前的旧地址',
    );

    await w.get('button[aria-label="筛选使用情况"]').trigger('click');
    await flushPromises();
    const body = new DOMWrapper(document.body);
    for (const [value, label] of [
      ['bound', '已绑定账号'],
      ['replaced', '已换绑旧邮箱'],
      ['used_unbound', '已领取未确认'],
      ['account_deleted', '历史账号已删除'],
      ['registered_unbound', '历史注册无本地账号'],
    ]) {
      const option = body.find(`[data-filter-value="${value}"]`);
      expect(option.exists()).toBe(true);
      expect(option.text()).toContain(label);
    }
    await body.find('[data-filter-value="replaced"] input').setValue(true);
    await flushPromises();
    expect(w.get('.list-filter-summary').text()).toContain('使用情况：已换绑旧邮箱');
    expect(calls.filter((call) => call.path.startsWith('/api/outlook?')).at(-1)?.path).toContain(
      'usage=replaced',
    );
    expect(body.get('.list-filter-actions .list-filter-primary').text()).toBe('完成');
    await body.get('.list-filter-actions .list-filter-primary').trigger('click');
    await flushPromises();
    expect(body.find('.list-filter-popover').exists()).toBe(false);

    await w.get('button[aria-label="筛选使用情况"]').trigger('click');
    await flushPromises();
    await body.get('.list-filter-actions button').trigger('click');
    await flushPromises();
    expect(body.find('.list-filter-popover').exists()).toBe(false);
    expect(w.find('.list-filter-summary').exists()).toBe(false);
    await w
      .findAll('button.ui-link--danger')
      .find((button) => button.element.closest('tr')?.textContent?.includes('bound@example.test'))!
      .trigger('click');
    await flushPromises();
    expect(deps.notify).toHaveBeenCalledTimes(1);
    expect(deps.notify).toHaveBeenCalledWith(expect.stringContaining('存在本地址账号，已跳过删除'), {
      tone: 'warning',
    });
    expect(w.get('section[aria-label="邮箱池"]').text()).not.toContain('存在本地址账号，已跳过删除');
  });
  it('批量删除时显示进行中的命令，结束后只在全局通知显示结果和逐项原因', async () => {
    const pending = deferred<unknown>();
    const { w, deps } = await page('list', (f) => {
      f.handlers.set('/api/outlook', () => ({
        items: [
          {
            source: 'outlook',
            email: 'keep@example.test',
            status: 'used',
            usage_state: 'bound',
            registered_account_id: 1,
          },
          {
            source: 'outlook',
            email: 'skip@example.test',
            status: 'used',
            usage_state: 'registered_unbound',
          },
        ],
        total: 2,
      }));
      f.handlers.set('/api/outlook/delete-bulk', () => ({ ok: true, accepted: true, command_id: '101' }));
      f.handlers.set('/api/bulk-mutations/101', () => pending.promise);
    });
    await w.get('input[aria-label="选择邮箱 keep@example.test"]').setValue(true);
    await w.get('input[aria-label="选择邮箱 skip@example.test"]').setValue(true);
    await w
      .findAll('button')
      .find((button) => button.text() === '删除选中')!
      .trigger('click');
    await flushPromises();
    const inventory = w.get('section[aria-label="邮箱池"]');
    expect(inventory.text()).toContain('命令 101');
    expect(deps.notify).not.toHaveBeenCalled();
    pending.resolve({
      ok: true,
      command_id: '101',
      status: 'partial_success',
      items: [
        { key: 'outlook:keep@example.test', status: 'updated', data: { sync: { lease_retained: true } } },
        { key: 'outlook:skip@example.test', status: 'skipped', reason: '存在本地址账号，已跳过删除' },
      ],
    });
    await flushPromises();
    expect(deps.notify).toHaveBeenCalledTimes(1);
    expect(deps.notify).toHaveBeenCalledWith('已删除 1 个，跳过 1 个', {
      tone: 'warning',
      details: '其中 1 个已保留原租约\nskip@example.test：存在本地址账号，已跳过删除',
    });
    expect(inventory.text()).not.toMatch(/命令 101|已保留原租约|存在本地址账号，已跳过删除/);
  });
  it('工具栏保留筛选标签和选中数，总数只显示在分页栏', async () => {
    const { w, calls } = await page();
    const inventory = w.get('section[aria-label="邮箱池"]');
    const toolbar = inventory.get('.em-toolbar');
    expect(inventory.find('[data-email-count-row]').exists()).toBe(false);
    for (const name of ['复制当前页', '导入邮箱', '从 Butler 导入', '恢复列宽', '刷新'])
      expect(w.findAll('button').some((b) => b.text() === name)).toBe(true);
    expect(w.findAll('thead button').some((b) => b.attributes('aria-label') === '筛选状态')).toBe(true);
    await w.get('button[aria-label="筛选状态"]').trigger('click');
    await flushPromises();
    const body = new DOMWrapper(document.body);
    expect(body.find('[data-filter-value="available"]').exists()).toBe(false);
    await body.get('.list-filter-popover input[type=radio][value=used]').setValue(true);
    await flushPromises();
    expect(toolbar.get('.list-filter-summary').text()).toContain('状态：已用');
    expect(calls.filter((c) => c.path.startsWith('/api/outlook?')).at(-1)?.path).toContain('status=used');
    await inventory.get('input[aria-label="选择邮箱 resource@example.test"]').setValue(true);
    expect(toolbar.text()).toContain('已选 1 个邮箱');
    expect(toolbar.text()).toContain('标记未使用');
    expect(inventory.find('.ui-list-bulkbar').exists()).toBe(false);
    expect(toolbar.text()).not.toContain('45');
    expect(w.find('.list-pagination__jump').exists()).toBe(true);
    expect(inventory.get('.list-pagination__range').text()).toContain('共 45 条');
    await toolbar.get('button[aria-label="移除status筛选"]').trigger('click');
    await flushPromises();
    expect(toolbar.find('.list-filter-summary').exists()).toBe(false);
    const lastInventoryRead = calls.filter((c) => c.path.startsWith('/api/outlook?')).at(-1);
    expect(lastInventoryRead?.path).toMatch(/[?&]status=(?:&|$)/);
    expect(w.get('[data-email-note] summary').text().trim().length).toBeLessThanOrEqual(10);
    expect(w.get('[data-email-note] summary').text().trim()).toBe('备注记录');
    expect(w.get('section[aria-label="邮箱池"]').findAll('thead tr')).toHaveLength(1);
  });
  it('提交和清除最近活动日期时只读一次首页并保留状态筛选', async () => {
    const { w, calls } = await page();
    const body = new DOMWrapper(document.body);
    await w.get('button[aria-label="筛选状态"]').trigger('click');
    await flushPromises();
    await body.get('.list-filter-popover input[type=radio][value=used]').setValue(true);
    await flushPromises();
    await body.get('.list-filter-primary').trigger('click');
    await flushPromises();
    await w.get('button[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await w.get('button[aria-label="筛选最近活动"]').trigger('click');
    await flushPromises();
    const readParams = () =>
      calls
        .filter((call) => call.path.startsWith('/api/outlook?'))
        .map((call) => new URL(call.path, 'http://fixture').searchParams);
    calls.length = 0;
    await body.get('input[aria-label="最近活动"]').setValue('2026-11-16');
    await flushPromises();
    expect(
      readParams().map((query) => [query.get('page'), query.get('status'), query.get('used_date')]),
    ).toEqual([['1', 'used', '2026-11-16']]);
    expect(w.get('.list-filter-summary').text()).toContain('最近使用日期：2026-11-16');
    await body.get('.list-filter-primary').trigger('click');
    await flushPromises();
    calls.length = 0;
    await w.get('button[aria-label="移除used_date筛选"]').trigger('click');
    await flushPromises();
    expect(
      readParams().map((query) => [query.get('page'), query.get('status'), query.get('used_date')]),
    ).toEqual([['1', 'used', '']]);
    expect(w.get('.list-filter-summary').text()).toContain('状态：已用');
  });
  it.each([
    ['overview', 'derivations'],
    ['derivations', 'unknown'],
    ['unknown', 'overview'],
  ])('从 %s 切换到 %s 只显示库存，保留筛选和页码', async (initialView, nextView) => {
    const { w, calls } = await page(initialView);
    const inventory = w.get('section[aria-label="邮箱池"]');
    expect(inventory.isVisible()).toBe(true);
    expect(calls.map((call) => call.path.split('?')[0])).toEqual(['/api/outlook']);

    await inventory.get('button[aria-label="筛选状态"]').trigger('click');
    await flushPromises();
    await new DOMWrapper(document.body).get('.list-filter-popover input[value="used"]').setValue(true);
    await flushPromises();
    await inventory.get('button[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    const lastQuery = new URL(calls.at(-1)!.path, 'http://fixture').searchParams;
    expect(lastQuery.get('status')).toBe('used');
    expect(lastQuery.get('page')).toBe('2');

    const readCount = calls.length;
    w.vm.setView(nextView);
    await flushPromises();
    expect(inventory.isVisible()).toBe(true);
    expect(inventory.get('.list-filter-summary').text()).toContain('状态：已用');
    expect(inventory.get('button[aria-current="page"]').text()).toBe('2');
    expect(calls).toHaveLength(readCount);
    expect(calls.some((call) => call.path.startsWith('/api/dashboard'))).toBe(false);
  });
  it('keeps expanded evidence after refresh and closes heading portals when hidden', async () => {
    const { w } = await page();
    const details = w.get('[data-email-note]');
    (details.element as HTMLDetailsElement).open = true;
    await w
      .findAll('button')
      .find((b) => b.text() === '刷新')!
      .trigger('click');
    await flushPromises();
    expect((w.get('[data-email-note]').element as HTMLDetailsElement).open).toBe(true);
    await w.get('button[aria-label="筛选状态"]').trigger('click');
    await flushPromises();
    expect(new DOMWrapper(document.body).find('.list-filter-popover').exists()).toBe(true);
    w.vm.setVisible(false);
    await flushPromises();
    expect(new DOMWrapper(document.body).find('.list-filter-popover').exists()).toBe(false);
  });
  it('本地导入受理后保留窗口并刷新库存', async () => {
    const { w, handlers, calls, deps } = await page();
    handlers.set('/api/outlook/import-preview', () => ({ new: 1, total_lines: 1, valid: 1 }));
    handlers.set('/api/outlook/import', () => ({ inserted: 1, accepted_count: 1, parsed: 1 }));
    await w
      .findAll('button')
      .find((b) => b.text() === '导入邮箱')!
      .trigger('click');
    await flushPromises();
    await w.get('textarea[aria-label="邮箱资源"]').setValue('email----password----client----refresh');
    await w.get('button[data-local-submit]').trigger('click');
    await flushPromises();
    expect((w.get('dialog[data-email-local-import]').element as HTMLDialogElement).open).toBe(true);
    expect(deps.notify).toHaveBeenCalledTimes(1);
    expect(deps.notify).toHaveBeenCalledWith(
      expect.stringContaining('已接收 1'),
      expect.objectContaining({ tone: 'success' }),
    );
    expect(w.text()).not.toContain('已接收 1');
    expect(calls.filter((call) => call.path.startsWith('/api/outlook?'))).toHaveLength(2);
    expect(calls.some((call) => call.path.startsWith('/api/dashboard'))).toBe(false);
    expect(calls.some((c) => c.path === '/api/email-butler/imports')).toBe(false);
    expect(calls.some((c) => c.path.startsWith('/api/email-service-sync'))).toBe(false);
  });
  it('列表按钮显示 Butler 导入进度，打开后可查看原始筛选和运行状态', async () => {
    localStorage.setItem(
      'turb.butler-import.v1',
      JSON.stringify({
        request_id: 'original',
        preview_token: 'preview',
        batch_id: 'batch',
        batch_status: 'running',
        filters: { provider: 'auto', count: 30 },
      }),
    );
    const { w } = await page('list', (f) =>
      f.handlers.set('/api/email-butler/imports/batch', () => ({
        batch: {
          batch_id: 'batch',
          status: 'running',
          imported: 2,
          skipped: 1,
          failed: 1,
          unknown: 1,
          pending: 20,
          submitting: 5,
          total: 30,
          requested: 30,
          can_retry: true,
          can_cancel: true,
        },
      })),
    );
    const opener = w.get('button[data-butler-opener]');
    expect(opener.text()).toBe('Butler 导入中 · 2/30');
    await opener.trigger('click');
    await flushPromises();
    expect(w.get('dialog[data-email-butler-import]').text()).toContain('全部来源');
    expect(w.get('dialog[data-email-butler-import]').text()).toContain('已处理 5 / 30');
    expect(w.get('dialog[data-email-butler-import]').text()).toContain('关闭，后台继续');
    expect(w.get('dialog[data-email-butler-import]').text()).not.toContain('继续原批次');
    await w.get('button[aria-label="关闭 Butler 导入窗口"]').trigger('click');
    await flushPromises();
    expect(w.find('button[aria-label="查看 Butler 导入进度"]').exists()).toBe(true);
  });
  it('hides recovery after completed/cancelled restore while preserving a result opener', async () => {
    for (const status of ['completed', 'cancelled']) {
      localStorage.setItem(
        'turb.butler-import.v1',
        JSON.stringify({
          request_id: 'original',
          preview_token: 'preview',
          batch_id: 'batch',
          batch_status: status,
          filters: { provider: 'icloud_hme', count: 2 },
        }),
      );
      const { w } = await page('list', (f) =>
        f.handlers.set('/api/email-butler/imports/batch', () => ({
          batch: {
            batch_id: 'batch',
            status: status === 'cancelled' ? 'running' : 'completed',
            imported: 2,
            total: 2,
            can_retry: false,
          },
        })),
      );
      expect(w.find('button[aria-label="查看 Butler 导入进度"]').exists()).toBe(false);
      expect(w.get('button[data-butler-opener]').text()).toBe('查看 Butler 导入');
      expect((w.get('dialog[data-email-butler-import]').element as HTMLDialogElement).open).toBe(false);
    }
  });
  it('opens row actions in an anchored menu and colors status values', async () => {
    const { w } = await page();
    expect(w.get('td .em-tone.is-active').text()).toContain('已用');
    await w.get('button[aria-label^="更多邮箱操作"]').trigger('click');
    await flushPromises();
    const body = new DOMWrapper(document.body);
    const menu = body.get('.em-row-menu');
    expect(menu.text()).toContain('恢复可用');
    expect(menu.text()).toContain('停用');
    expect(menu.text()).toContain('标失败');
    await menu
      .findAll('button')
      .find((button) => button.text() === '停用')!
      .trigger('click');
    await flushPromises();
    expect(body.find('.em-row-menu').exists()).toBe(false);
  });
  it('列宽调整不读取库存，跨页选择与单行复制保持完整来源身份', async () => {
    const { w, calls, deps } = await page('list', (f) => {
      f.handlers.set('/api/outlook', () => {
        const query = new URL(f.calls.at(-1)!.path, 'http://fixture').searchParams;
        const source = query.get('page') === '2' ? 'email_butler' : 'outlook';
        return { items: [{ source, email: 'same@example.test', status: 'used' }], total: 45 };
      });
      f.handlers.set('/api/outlook/secret', () => ({ value: 'copied-line' }));
    });
    const initialWidth = w.findAll('col')[1]!.attributes('style');
    const reads = calls.filter((call) => call.path.startsWith('/api/outlook?')).length;
    await w.get('button[aria-label="调整邮箱列宽，方向键调整"]').trigger('keydown', { key: 'ArrowRight' });
    expect(w.findAll('col')[1]!.attributes('style')).not.toBe(initialWidth);
    await w
      .findAll('button')
      .find((button) => button.text() === '恢复列宽')!
      .trigger('click');
    expect(w.findAll('col')[1]!.attributes('style')).toBe(initialWidth);
    expect(calls.filter((call) => call.path.startsWith('/api/outlook?'))).toHaveLength(reads);
    await w.get('input[aria-label="选择邮箱 same@example.test"]').setValue(true);
    await w.get('button[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
    await w.get('input[aria-label="选择邮箱 same@example.test"]').setValue(true);
    expect(w.get('.em-toolbar').text()).toContain('已选 2 个邮箱');
    await w
      .findAll('button')
      .find((button) => button.text() === '复制素材')!
      .trigger('click');
    await flushPromises();
    const secret = new URL(
      calls.find((call) => call.path.startsWith('/api/outlook/secret?'))!.path,
      'http://fixture',
    );
    expect(secret.searchParams.get('source')).toBe('email_butler');
    expect(secret.searchParams.get('email')).toBe('same@example.test');
    expect(deps.clipboard).toHaveBeenCalledWith('copied-line');
    await w.get('button[aria-label="第 1 页"]').trigger('click');
    await flushPromises();
    expect(
      (w.get('input[aria-label="选择邮箱 same@example.test"]').element as HTMLInputElement).checked,
    ).toBe(true);
  });
  it('changes page size atomically with one final page-one read', async () => {
    const { w, calls } = await page();
    const section = w.get('section[aria-label="邮箱池"]');
    await section
      .findAll('button')
      .find((button) => button.text() === '下一页')!
      .trigger('click');
    await flushPromises();
    calls.length = 0;
    await section.get('select[aria-label="每页条数"]').setValue('50');
    await flushPromises();
    const reads = calls.filter((call) => call.path.startsWith('/api/outlook?'));
    expect(reads).toHaveLength(1);
    expect(reads[0]!.path).toContain('page=1&page_size=50');
  });
  it('在库存选择粘贴导入 Butler 已有租约时显示帮助和完整地址示例', async () => {
    const { w, calls } = await page();
    await w
      .findAll('button')
      .find((button) => button.text() === '导入邮箱')!
      .trigger('click');
    await flushPromises();
    const dialog = w.get('dialog[data-email-local-import]');
    await dialog.get('select[aria-label="导入类型"]').setValue('email_butler');
    expect(dialog.text()).toContain('手动导入仅恢复本人原租约');
    expect(dialog.get('textarea').attributes('placeholder')).toContain('owned@icloud.com');
    expect(dialog.get('textarea').attributes('placeholder')).toContain('owned@outlook.com');
    expect(calls.some((call) => call.path === '/api/email-butler/imports')).toBe(false);
  });
});
