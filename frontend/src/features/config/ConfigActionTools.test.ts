import { DOMWrapper, mount, flushPromises } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import { effectScope } from 'vue';
import ConfigActionTools from './ConfigActionTools.vue';
import { createConfigDraft } from './useConfigDraft';
import { createConfigActions } from './configActions';
import { useConfigActions } from './useConfigActions';
import type { ConfigField } from './contracts';

const owners: ReturnType<typeof createConfigDraft>[] = [];
const actions: ReturnType<typeof createConfigActions>[] = [];
const wrappers: ReturnType<typeof mount>[] = [];
function fixture() {
  const fields = [
    { key: 'ROXY_WORKSPACE_ID', value: '7', label: '团队', group: 'RoxyBrowser', type: 'str' },
    { key: 'ROXY_PROJECT_ID', value: '8', label: '项目', group: 'RoxyBrowser', type: 'str' },
  ] as ConfigField[];
  const save = vi.fn(async () => ({ ok: true, updated: ['ROXY_WORKSPACE_ID', 'ROXY_PROJECT_ID'] }));
  const owner = createConfigDraft({
    initialFields: fields,
    api: { getSchema: async () => fields, save, invalidate() {} },
  });
  owners.push(owner);
  return { owner, save };
}
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  actions.splice(0).forEach((item) => item.dispose());
  owners.splice(0).forEach((item) => item.dispose());
  vi.useRealTimers();
});

it('Roxy component supports searchable workspace selection in the sole draft owner and saves only selected IDs', async () => {
  const { owner, save } = fixture();
  const action = createConfigActions(owner, {
    request: async () => ({
      items: [
        { id: '1', projectId: '2', label: '团队一 / 项目A' },
        { id: '10', projectId: '20', label: '运营团队 / 项目B' },
      ],
    }),
  });
  actions.push(action);
  const wrapper = mount(ConfigActionTools, {
    attachTo: document.body,
    props: { owner, actions: action, tool: 'roxy' },
  });
  wrappers.push(wrapper);
  await wrapper.get('[data-config-action="load-roxy"]').trigger('click');
  await flushPromises();
  const picker = wrapper.get('[data-roxy-workspace-picker]');
  const page = new DOMWrapper(document.body);
  const menu = () => page.get('.config-vue-picker-menu');
  await picker.trigger('click');
  await flushPromises();
  expect(menu().findAll('[data-choice]')).toHaveLength(2);
  await menu().get('input[type="search"]').setValue('团队一');
  expect(menu().findAll('[data-choice]')).toHaveLength(1);
  await menu().get('[data-choice]').trigger('click');
  expect(owner.readField('ROXY_WORKSPACE_ID')).toBe('1');
  expect(owner.readField('ROXY_PROJECT_ID')).toBe('2');
  expect(save).not.toHaveBeenCalled();
  await picker.trigger('click');
  await flushPromises();
  await menu().get('input[type="search"]').setValue('20');
  expect(menu().findAll('[data-choice]')).toHaveLength(1);
  expect(menu().get('[data-choice]').text()).toContain('运营团队 / 项目B');
  await wrapper.get('[data-config-action="save-roxy"]').trigger('click');
  await flushPromises();
  expect(save).toHaveBeenCalledWith({ ROXY_WORKSPACE_ID: '1', ROXY_PROJECT_ID: '2' });
});
it('并发迁移预览失败时只在页内显示原因和重试，恢复时发送成功通知', async () => {
  const { owner } = fixture();
  const notify = vi.fn();
  let previewFails = true;
  const request = vi.fn(async (path: string) => {
    if (path.includes('preview')) {
      if (previewFails) throw new Error('预览不可用');
      return { ok: true, migration_required: true, notes: ['检查各类型上限'] };
    }
    return { ok: true, migration_required: true, global: { occupied: 1, limit: 4 }, types: [] };
  });
  const action = createConfigActions(owner, { request, notify });
  actions.push(action);
  const wrapper = mount(ConfigActionTools, {
    props: { owner, actions: action, tool: 'concurrency', active: true },
  });
  wrappers.push(wrapper);
  await flushPromises();
  const retries = () => wrapper.findAll('button').filter((button) => button.text() === '重试迁移预览');
  const failure = '迁移预览暂不可用，请刷新重试。';
  expect(notify).not.toHaveBeenCalled();
  expect(wrapper.findAll('[role="alert"]')).toHaveLength(1);
  expect(wrapper.get('[role="alert"]').text()).toContain(failure);
  expect(retries()).toHaveLength(1);

  await retries()[0]!.trigger('click');
  await flushPromises();
  expect(notify).not.toHaveBeenCalled();
  expect(wrapper.findAll('[role="alert"]')).toHaveLength(1);
  expect(wrapper.get('[role="alert"]').text()).toContain(failure);
  expect(retries()).toHaveLength(1);

  previewFails = false;
  await retries()[0]!.trigger('click');
  await flushPromises();
  expect(notify).toHaveBeenCalledExactlyOnceWith('迁移预览已刷新', { tone: 'success' });
  expect(wrapper.find('[role="alert"]').exists()).toBe(false);
  expect(retries()).toHaveLength(0);
  expect(wrapper.text()).toContain('检查各类型上限');
});
it('并发状态保留全局计数、注册批次限制与账号占用原因', async () => {
  const { owner } = fixture();
  const action = createConfigActions(owner, {
    request: async (path) =>
      path.includes('preview')
        ? { ok: true, migration_required: false }
        : {
            ok: true,
            global: { occupied: 1, limit: 4, reserved: 1, executing: 0, cleaning: 0, debug_hold: 0 },
            queued: 2,
            batches: [{ batch_id: '注册批次', occupied: 1, limit: 3 }],
            types: [
              {
                key: 'ACCOUNT_PLAN_CHECK_WORKERS',
                label: '查套餐',
                occupied: 1,
                limit: 2,
                queued: 2,
                blocked_by: [
                  { code: 'global_capacity', occupied: 4, limit: 4 },
                  { code: 'batch_capacity' },
                  { code: 'account_busy' },
                ],
              },
            ],
          },
  });
  actions.push(action);
  const wrapper = mount(ConfigActionTools, { props: { owner, actions: action, tool: 'concurrency' } });
  wrappers.push(wrapper);
  await flushPromises();

  expect(action.states.concurrency.text).toBe(
    '当前占用 1 / 4；预约 1 · 执行 0 · 清理 0 · 调试保留 0；排队 2',
  );
  expect(wrapper.get('.config-concurrency-extra').text()).toBe('注册批次：1 / 3');
  expect(wrapper.get('.config-concurrency-types').text()).toContain(
    '等待全局空位（4/4）；等待当前批次空位；账号正由其他任务使用',
  );
});
it('Sentinel mount starts observation and deactivation stops subsequent polling', async () => {
  vi.useFakeTimers();
  const { owner } = fixture();
  const request = vi.fn(async () => ({ ok: true, running: true }));
  const action = createConfigActions(owner, { request });
  actions.push(action);
  const wrapper = mount(ConfigActionTools, {
    props: { owner, actions: action, tool: 'sentinel', active: true },
  });
  wrappers.push(wrapper);
  await flushPromises();
  expect(request).toHaveBeenCalledTimes(1);
  await wrapper.setProps({ active: false });
  await vi.advanceTimersByTimeAsync(4500);
  expect(request).toHaveBeenCalledTimes(1);
});
it('scope cleanup removes the visibility listener and stops polling', async () => {
  vi.useFakeTimers();
  const { owner } = fixture();
  const request = vi.fn(async () => ({ ok: true, running: true }));
  const remove = vi.spyOn(document, 'removeEventListener');
  const scope = effectScope();
  const action = scope.run(() => useConfigActions(owner, { request }))!;
  action.setVisible('sentinel', true);
  await flushPromises();
  scope.stop();
  await vi.advanceTimersByTimeAsync(4500);
  expect(request).toHaveBeenCalledTimes(1);
  expect(remove).toHaveBeenCalledWith('visibilitychange', expect.any(Function));
});
