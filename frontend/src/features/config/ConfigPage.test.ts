import { afterEach, describe, it, expect, vi } from 'vitest';
import { DOMWrapper, mount, flushPromises } from '@vue/test-utils';
import { nextTick } from 'vue';
import ConfigPage from './ConfigPage.vue';
import ConfigField from './ConfigField.vue';
import { resetDialogStateForTests } from '../../shared/dialogService';
import { createConfigDraft } from './useConfigDraft';
import { createConfigActions } from './configActions';
import type { ConfigApi, ConfigField as Field, ConfigValue } from './contracts';
const field = (key: string, group: string, value: ConfigValue = '', extra: Partial<Field> = {}): Field => ({
  key,
  group,
  value,
  label: key,
  type: 'str',
  ...extra,
});
const disposers: (() => void)[] = [];
afterEach(() => {
  resetDialogStateForTests();
  disposers.splice(0).forEach((dispose) => dispose());
  localStorage.clear();
  vi.restoreAllMocks();
});
function setup(
  fields: Field[],
  notify = vi.fn(),
  extraProps: { confirm?: (message: string) => boolean | Promise<boolean> } = {},
) {
  const api: ConfigApi = {
    getSchema: vi.fn(async () => fields),
    save: vi.fn(async (updates) => ({ ok: true, updated: Object.keys(updates), reloaded: true })),
    invalidate: vi.fn(),
  };
  const owner = createConfigDraft({ api, initialFields: fields, notify });
  const request = vi.fn(async () => ({ ok: true }));
  const actions = createConfigActions(owner, { request, notify });
  const wrapper = mount(ConfigPage, {
    props: { owner, actions, notify, ...extraProps },
    attachTo: document.body,
  });
  disposers.push(() => {
    wrapper.unmount();
    actions.dispose();
    owner.dispose();
  });
  return { owner, api, actions, request, notify, wrapper };
}
async function search(wrapper: ReturnType<typeof mount>, value: string) {
  await wrapper.get('#config-vue-search').setValue(value);
  await nextTick();
}
async function openPicker(trigger: Pick<DOMWrapper<Element>, 'trigger' | 'attributes'>) {
  await trigger.trigger('click');
  await flushPromises();
  expect(trigger.attributes('aria-expanded')).toBe('true');
  return new DOMWrapper(document.body).get('.config-vue-picker-menu');
}
describe('configuration renderer with one draft owner', () => {
  it('在刷新 AT 页保存刷新专用产物，不覆盖注册原产物', async () => {
    const { owner, wrapper, api } = setup([
      field('SENTINEL_RS_BIN', '注册主链路', '/fixture/original'),
      field('ACCOUNT_AT_REFRESH_DRIVER', '账号补全', 'rust'),
      field('SENTINEL_RS_REFRESH_BIN', '账号补全', '', { label: 'Rust 刷新专用二进制' }),
    ]);
    await flushPromises();
    await wrapper.get('[data-config-domain-v2="刷新 AT"]').trigger('click');
    const input = wrapper.get('[data-key="SENTINEL_RS_REFRESH_BIN"]');
    await input.setValue('/fixture/refresh');
    expect(owner.readField('SENTINEL_RS_BIN')).toBe('/fixture/original');
    await wrapper.get('.config-vue-savebar .primary').trigger('click');
    await flushPromises();
    expect(api.save).toHaveBeenCalledWith({ SENTINEL_RS_REFRESH_BIN: '/fixture/refresh' });
  });
  it('在服务集成展示链动 Token 获取按钮，获取期间禁用并将结果留在全表保存草稿', async () => {
    const { owner, wrapper, request, api } = setup([
      field('REGISTER_NAME', '注册主链路', '原名称'),
      field('SALES_LIANDONG_TOKEN', '链动小铺', '', { secret: true, label: '链动小铺 Token' }),
    ]);
    await flushPromises();
    await wrapper.get('[data-key="REGISTER_NAME"]').setValue('新名称');
    await wrapper.get('[data-config-nav="服务集成"]').trigger('click');
    await wrapper.get('[data-config-domain-v2="链动小铺"]').trigger('click');
    const row = wrapper.get('[data-config-setting="SALES_LIANDONG_TOKEN"]');
    const button = row.get('[data-config-field-action="SALES_LIANDONG_TOKEN"]');
    expect(button.text()).toBe('从浏览器获取');
    expect(button.attributes('aria-label')).toBe('从 Chrome 获取链动小铺 Token');
    let resolve!: (value: unknown) => void;
    request.mockImplementationOnce(
      () =>
        new Promise((done) => {
          resolve = done;
        }) as never,
    );
    await button.trigger('click');
    await flushPromises();
    expect(button.attributes()).toHaveProperty('disabled');
    expect(button.text()).toBe('获取中…');
    expect(row.get('.config-field-actions').attributes('aria-busy')).toBe('true');
    resolve({ ok: true, token: '浏览器凭证', merchant_id: '19' });
    await flushPromises();
    expect(button.attributes()).not.toHaveProperty('disabled');
    expect(owner.secretDraft('SALES_LIANDONG_TOKEN')).toEqual({ mode: 'set', value: '浏览器凭证' });
    expect(row.get('[data-key="SALES_LIANDONG_TOKEN"]').element).toHaveProperty('value', '浏览器凭证');
    expect(api.save).not.toHaveBeenCalled();
    expect(row.get('[role="status"]').text()).toContain('待保存');
    expect(wrapper.text()).toContain('已从 Chrome 获取并校验，请保存配置后检查连接。');
    await wrapper.get('.config-vue-savebar .primary').trigger('click');
    await flushPromises();
    expect(api.save).toHaveBeenCalledWith({ REGISTER_NAME: '新名称', SALES_LIANDONG_TOKEN: '浏览器凭证' });
  });
  it('链动浏览器获取失败时在字段旁展示恢复提示并保留输入', async () => {
    const { owner, wrapper, request } = setup([
      field('SALES_LIANDONG_TOKEN', '链动小铺', '', { secret: true }),
    ]);
    await flushPromises();
    await wrapper.get('[data-key="SALES_LIANDONG_TOKEN"]').setValue('原有草稿');
    request.mockResolvedValueOnce({
      ok: false,
      error_code: 'sales_browser_token_missing',
      error: '原始异常',
    } as never);
    await wrapper.get('[data-config-field-action="SALES_LIANDONG_TOKEN"]').trigger('click');
    await flushPromises();
    const row = wrapper.get('[data-config-setting="SALES_LIANDONG_TOKEN"]');
    expect(row.get('[role="alert"]').text()).toContain('未找到链动小铺登录凭证');
    expect(row.get('[role="alert"]').text()).toContain('登录');
    expect(owner.secretDraft('SALES_LIANDONG_TOKEN')).toEqual({ mode: 'set', value: '原有草稿' });
    expect(row.text()).not.toContain('原始异常');
  });
  it('将国家选项渲染到表单行之外，并在选择后还原焦点', async () => {
    const { owner, wrapper } = setup([
      field('PROXY_POOL_DEFAULT_COUNTRY', '代理与网络', 'JP', { country_codes: ['JP', 'US', 'DE'] }),
    ]);
    await search(wrapper, 'PROXY_POOL_DEFAULT_COUNTRY');
    const row = wrapper.get('[data-config-setting="PROXY_POOL_DEFAULT_COUNTRY"]');
    const trigger = row.get('.config-vue-picker');
    const menu = await openPicker(trigger);
    expect(row.find('.config-vue-picker-menu').exists()).toBe(false);
    expect(trigger.attributes('aria-controls')).toBe(menu.attributes('id'));
    expect(menu.attributes('aria-labelledby')).toBe(trigger.attributes('id'));
    const input = menu.get('input[type="search"]');
    expect(document.activeElement).toBe(input.element);
    await input.setValue('US');
    await input.trigger('keydown', { key: 'Enter' });
    await vi.waitFor(() => {
      expect(document.querySelector('.config-vue-picker-menu')).toBeNull();
      expect(document.activeElement).toBe(trigger.element);
    });
    expect(owner.readField('PROXY_POOL_DEFAULT_COUNTRY')).toBe('US');
  });
  it('keeps cross-menu drafts and submits one full save without menu HTTP', async () => {
    const { owner, api, wrapper } = setup([
      field('REGISTER_NAME', '注册主链路', 'old'),
      field('C2A_API_BASE', 'C2A', 'old'),
    ]);
    await flushPromises();
    await wrapper.get('[data-key="REGISTER_NAME"]').setValue('new');
    await wrapper.get('[data-config-nav="服务集成"]').trigger('click');
    await wrapper.get('[data-key="C2A_API_BASE"]').setValue('new-base');
    expect(owner.dirtyCount.value).toBe(2);
    expect(api.getSchema).toHaveBeenCalledTimes(0);
    await wrapper.get('.config-vue-savebar .primary').trigger('click');
    await flushPromises();
    expect(api.save).toHaveBeenCalledWith({ REGISTER_NAME: 'new', C2A_API_BASE: 'new-base' });
  });
  it('searches exact fields into correct subsections, preserves one editor, and clears menu filtering', async () => {
    const { wrapper } = setup([
      field('PLAN_CHECK_AUTO_REFRESH_AT_ENABLED', '代理与网络', true, { type: 'bool' }),
      field('ACCOUNT_AT_REFRESH_COUNTRY', '注册与账号', '', { country_codes: ['JP', 'US', 'NA'] }),
      field('CODEX_OAUTH_AUTO_UPLOAD_SUB2API', 'Codex', false, { type: 'bool' }),
      field('C2A_API_KEY', 'C2A', '', { secret: true }),
    ]);
    await flushPromises();
    await search(wrapper, 'CODEX_OAUTH_AUTO_UPLOAD_SUB2API');
    expect(wrapper.get('[data-config-section]').attributes('data-config-section')).toBe('Sub2API');
    expect(wrapper.get('[data-config-subsection="自动同步"]').attributes('aria-pressed')).toBe('true');
    expect(wrapper.findAll('[data-key="CODEX_OAUTH_AUTO_UPLOAD_SUB2API"]')).toHaveLength(1);
    await search(wrapper, 'ACCOUNT_AT_REFRESH_COUNTRY');
    expect(wrapper.get('[data-key="ACCOUNT_AT_REFRESH_COUNTRY"]').text()).toContain('跟随注册国家');
    await search(wrapper, '');
    expect(wrapper.findAll('[data-config-nav]')).toHaveLength(2);
  });
  it('keeps secret and composite raw drafts across navigation without browser persistence', async () => {
    const { owner, wrapper } = setup([
      field('PROXY_POOL_WAIT_TIMEOUT', '代理与网络', 0, { type: 'int' }),
      field('SMS_MAX_PRICE', '接码平台', ''),
      field('C2A_API_KEY', 'C2A', '', { secret: true, configured: true }),
    ]);
    await flushPromises();
    await search(wrapper, 'PROXY_POOL_WAIT_TIMEOUT');
    await wrapper.get('[data-key="PROXY_POOL_WAIT_TIMEOUT"]').setValue('timed');
    await wrapper.get('[aria-label="限时等待秒数"]').setValue('');
    expect(owner.readField('PROXY_POOL_WAIT_TIMEOUT')).toBeNull();
    await search(wrapper, 'C2A_API_KEY');
    await wrapper.get('[data-key="C2A_API_KEY"]').setValue('private-draft');
    await search(wrapper, 'SMS_MAX_PRICE');
    await wrapper.get('[data-key="SMS_MAX_PRICE"]').setValue('limited');
    await wrapper.get('[aria-label="短信价格上限"]').setValue('');
    await search(wrapper, 'PROXY_POOL_WAIT_TIMEOUT');
    expect(wrapper.get('[aria-label="限时等待秒数"]').element).toHaveProperty('value', '');
    expect(owner.readComposite('SMS_MAX_PRICE')?.mode).toBe('limited');
    expect(JSON.stringify(localStorage)).not.toContain('private-draft');
    await search(wrapper, 'C2A_API_KEY');
    expect(wrapper.get('[data-key="C2A_API_KEY"]').element).toHaveProperty('value', 'private-draft');
    await wrapper.get('[aria-label="明确清除C2A_API_KEY"]').trigger('click');
    expect(owner.secretDraft('C2A_API_KEY').mode).toBe('clear');
  });
  it('does not replace the focused input for ordinary typing and restores field focus for validation navigation', async () => {
    const { owner, wrapper } = setup([field('REGISTER_NAME', '注册主链路'), field('C2A_API_BASE', 'C2A')]);
    await flushPromises();
    const input = wrapper.get('[data-key="REGISTER_NAME"]');
    (input.element as HTMLInputElement).focus();
    await input.setValue('abc');
    expect(wrapper.get('[data-key="REGISTER_NAME"]').element).toBe(input.element);
    expect(document.activeElement).toBe(input.element);
    owner.navigateField('C2A_API_BASE');
    await nextTick();
    await nextTick();
    expect(document.activeElement).toBe(wrapper.get('[data-key="C2A_API_BASE"]').element);
  });
  it('shows only selected proxy source except search; legacy values stay readonly', async () => {
    const { owner, wrapper } = setup([
      field('PROXY_POOL_SOURCE', '代理与网络', '1024proxy', {
        options: [
          { value: '1024proxy', label: '1024' },
          { value: '711proxy', label: '711' },
          { value: 'manual', label: '手动' },
        ],
      }),
      field('PROXY_1024_API_URL', '代理与网络'),
      field('PROXY_711_API_URL', '代理与网络'),
      field('PROXY_POOL', '代理与网络', '', { type: 'list_str_multiline' }),
      field('ACCOUNT_PLAN_CHECK_PROXY_MODE', '代理与网络', 'none'),
    ]);
    await flushPromises();
    await wrapper.get('[data-config-subsection="代理来源"]').trigger('click');
    expect(wrapper.find('[data-key="PROXY_1024_API_URL"]').exists()).toBe(true);
    expect(wrapper.find('[data-key="PROXY_711_API_URL"]').exists()).toBe(false);
    owner.setField('PROXY_POOL_SOURCE', 'manual');
    await nextTick();
    expect(wrapper.find('[data-key="PROXY_POOL"]').exists()).toBe(true);
    await search(wrapper, 'PROXY_711_API_URL');
    expect(wrapper.find('[data-key="PROXY_711_API_URL"]').exists()).toBe(true);
    await search(wrapper, 'ACCOUNT_PLAN_CHECK_PROXY_MODE');
    expect(wrapper.text()).toContain('兼容保留');
    expect(wrapper.find('[data-key="ACCOUNT_PLAN_CHECK_PROXY_MODE"]').exists()).toBe(false);
  });
  it('honors page visibility and action mounting without another draft owner', async () => {
    const { actions, wrapper } = setup([field('SYSTEM_FIELD', '通用配置')]);
    const visible = vi.spyOn(actions, 'setPageActive');
    await wrapper.setProps({ active: false });
    expect(visible).toHaveBeenLastCalledWith(false);
    expect(wrapper.find('[data-config-tool="sentinel"]').exists()).toBe(true);
  });
  it('honors deployment disabled fields and retains unknown select values and numeric zero', async () => {
    const fields = [
      field('TEST', '通用配置', 'unknown', {
        options: [
          { value: 'a', label: 'A' },
          { value: 'b', label: 'B' },
        ],
      }),
      field('ZERO', '通用配置', 0, { type: 'int' }),
      field('DISABLED', '通用配置', '', { readonly: true, reason: '当前部署不可用' }),
    ];
    const { owner } = setup(fields);
    const wrapper = mount(ConfigField, { props: { owner, field: fields[0]! } });
    expect(wrapper.get('select').element).toHaveProperty('value', 'unknown');
    wrapper.unmount();
    const zero = mount(ConfigField, { props: { owner, field: fields[1]! } });
    expect(zero.get('input').element).toHaveProperty('value', '0');
    zero.unmount();
    const disabled = mount(ConfigField, { props: { owner, field: fields[2]! } });
    expect(disabled.get('fieldset').attributes()).toHaveProperty('disabled');
    expect(disabled.text()).toContain('当前部署不可用');
    disabled.unmount();
  });
});

it('shows only a short preview for long help without a details toggle', async () => {
  const help =
    '第一句说明当前配置的作用和默认行为。第二句补充了更多细节和边界条件，第三句还有额外注意事项，第四句说明默认值和取值范围，第五句是最后的说明。';
  const { wrapper } = setup([field('LONG_HELP', '通用配置', '', { help })]);
  await flushPromises();
  const hint = wrapper.get('[data-config-setting="LONG_HELP"] .hint');
  expect(hint.text()).toContain('第一句说明当前配置的作用和默认行为。');
  expect(hint.text()).not.toContain('第五句是最后的说明');
  expect(hint.find('button').exists()).toBe(false);
});

it('keeps critical help fully visible without a details link', async () => {
  const help =
    '管理员 Key 保存在 .env（C2A_API_KEY）。首次配置、轮换或清除后，需重启该部署的 Worker 才会生效。';
  const { wrapper } = setup([field('C2A_API_KEY', 'C2A', '', { help, secret: true })]);
  await flushPromises();
  const hint = wrapper.get('[data-config-setting="C2A_API_KEY"] .hint');
  expect(hint.text()).toContain('需重启该部署的 Worker');
  expect(hint.find('button').exists()).toBe(false);
});

it('compacts structured option help into a key summary without a details toggle', async () => {
  const help = 'cpa=CPA生成并上传CPA；sub2=sub2生成并上传sub2；local=本地PKCE';
  const { wrapper } = setup([field('CODEX_AUTH_URL_SOURCE', 'Codex 授权路由', 'cpa', { help })]);
  await flushPromises();
  const hint = wrapper.get('[data-config-setting="CODEX_AUTH_URL_SOURCE"] .hint');
  expect(hint.text()).toContain('cpa / sub2 / local');
  expect(hint.text()).not.toContain('CPA生成并上传CPA');
  expect(hint.find('button').exists()).toBe(false);
});

it('keeps C2A monitor settings in scheduled tasks and submits a check from the connection page', async () => {
  const { wrapper, request, notify } = setup([
    field('C2A_API_BASE', 'C2A', 'saved-base'),
    field('C2A_MONITOR_ENABLED', 'C2A', false, { type: 'bool' }),
    field('C2A_MONITOR_INTERVAL_SECONDS', 'C2A', 300, { type: 'int' }),
    field('C2A_MONITOR_COOLDOWN_SECONDS', 'C2A', 300, { type: 'int' }),
    field('C2A_MONITOR_MAX_PER_CYCLE', 'C2A', 500, { type: 'int' }),
  ]);
  await flushPromises();
  await wrapper.get('[data-config-nav="系统与维护"]').trigger('click');
  await wrapper.get('[data-config-domain-v2="定时任务"]').trigger('click');
  expect(wrapper.get('[data-key="C2A_MONITOR_ENABLED"]').element).toHaveProperty('checked', false);
  expect(wrapper.get('[data-key="C2A_MONITOR_MAX_PER_CYCLE"]').element).toHaveProperty('value', '500');
  await wrapper.get('[data-config-nav="服务集成"]').trigger('click');
  await wrapper.get('[data-config-domain-v2="C2A"]').trigger('click');
  const tool = wrapper.get('[data-config-tool="c2a"]');
  expect(tool.find('.config-action-status').exists()).toBe(false);
  await wrapper.get('[data-key="C2A_API_BASE"]').setValue('draft-base');
  request.mockResolvedValueOnce({
    ok: true,
    monitor: {
      enabled: false,
      interval_seconds: 300,
      max_per_cycle: 500,
      state_available: true,
      repair_stages: { refresh_retry: 1, refresh_exhausted: 2 },
    },
  } as never);
  await tool
    .findAll('button')
    .find((button) => button.text() === '查看状态')!
    .trigger('click');
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith('/api/c2a/automation', expect.objectContaining({ method: 'GET' }));
  expect(notify).toHaveBeenLastCalledWith(expect.stringContaining('刷新冷却 1，刷新失败已跳过 2'), {
    tone: 'info',
  });
  request.mockResolvedValueOnce({ ok: true, accepted: true, task_id: '101', run_id: '202' } as never);
  await tool.get('[data-config-action="check-c2a"]').trigger('click');
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith(
    '/api/c2a/automation/check',
    expect.objectContaining({ method: 'POST', body: '{}' }),
  );
  expect(notify).toHaveBeenLastCalledWith(expect.stringContaining('任务 #101'), { tone: 'success' });
});

it('hides savebar after save, notifies on save outcomes, and keeps type-B inline errors', async () => {
  const { owner, api, notify, wrapper } = setup([field('REGISTER_NAME', '注册主链路', 'old')]);
  await flushPromises();
  expect(wrapper.find('.config-vue-savebar').exists()).toBe(false);
  await wrapper.get('[data-key="REGISTER_NAME"]').setValue('new');
  expect(wrapper.find('.config-vue-savebar').exists()).toBe(true);
  vi.mocked(api.save).mockResolvedValueOnce({
    ok: true,
    updated: ['REGISTER_NAME'],
    persisted_db_revision: 11,
    worker_application: { state: 'applied' },
  });
  await wrapper.get('.config-vue-savebar .primary').trigger('click');
  await flushPromises();
  expect(wrapper.find('.config-vue-savebar').exists()).toBe(false);
  expect(notify).toHaveBeenLastCalledWith('配置已保存 · 数据库保存版本 11 · Worker 已应用', {
    tone: 'success',
  });

  await wrapper.get('[data-key="REGISTER_NAME"]').setValue('broken');
  vi.mocked(api.save).mockRejectedValueOnce(new Error('network error'));
  await wrapper.get('.config-vue-savebar .primary').trigger('click');
  await flushPromises();
  expect(wrapper.find('.config-vue-banner.config-vue-error').exists()).toBe(false);
  expect(notify).toHaveBeenLastCalledWith('配置保存失败，草稿已保留', { tone: 'error' });
  expect(wrapper.find('.config-vue-savebar').exists()).toBe(true);
  expect(wrapper.get('.config-vue-savebar').text()).not.toContain('保存失败，请重试');

  vi.mocked(api.getSchema).mockRejectedValueOnce(new Error('read failed'));
  await owner.refresh({ force: true }).catch(() => {});
  await nextTick();
  expect(wrapper.get('.config-vue-banner.config-vue-error').text()).toContain('重新读取配置');
});

it('preserves monitor group ID input, saved group query, multi selection and blank all-groups scope', async () => {
  const { owner, wrapper, request, api } = setup([field('SUB2API_MONITOR_GROUP_IDS', '定时任务', '16，99')]);
  await flushPromises();
  await search(wrapper, 'SUB2API_MONITOR_GROUP_IDS');
  expect(wrapper.get('[data-sub2api-monitor-groups-status]').text()).toContain('16、99');
  expect(wrapper.get('[data-sub2api-monitor-group-id="99"]').element).toHaveProperty('checked', true);
  request.mockResolvedValueOnce({
    ok: true,
    groups: [
      { id: 16, name: 'Plus' },
      { id: 17, name: 'Free' },
    ],
  } as never);
  await wrapper.get('[data-query-sub2api-groups]').trigger('click');
  await flushPromises();
  expect(request).toHaveBeenLastCalledWith('/api/sub2api/groups', expect.objectContaining({ method: 'GET' }));
  await wrapper.get('[data-sub2api-monitor-group-id="17"]').setValue(true);
  expect(owner.readField('SUB2API_MONITOR_GROUP_IDS')).toBe('16,99,17');
  expect(api.save).not.toHaveBeenCalled();
  await wrapper.get('[data-key="SUB2API_MONITOR_GROUP_IDS"]').setValue('');
  expect(wrapper.get('[data-sub2api-monitor-groups-status]').text()).toContain('当前选择全部分组');
  expect(wrapper.get('[data-sub2api-monitor-group-id="16"]').element).toHaveProperty('checked', false);
});

it('filters Sub2API monitor groups by name or ID while preserving selection', async () => {
  const { owner, wrapper, request } = setup([field('SUB2API_MONITOR_GROUP_IDS', '定时任务', '16')]);
  await flushPromises();
  await search(wrapper, 'SUB2API_MONITOR_GROUP_IDS');
  request.mockResolvedValueOnce({
    ok: true,
    groups: [
      { id: 16, name: 'Plus 节点' },
      { id: 17, name: 'Free 池' },
      { id: 28, name: 'Team 专用' },
    ],
  } as never);
  await wrapper.get('[data-query-sub2api-groups]').trigger('click');
  await flushPromises();
  const filter = wrapper.get('[data-sub2api-monitor-group-search]');
  await filter.setValue('Team');
  expect(wrapper.findAll('[data-sub2api-monitor-group-id]')).toHaveLength(1);
  expect(wrapper.find('[data-sub2api-monitor-group-id="28"]').exists()).toBe(true);
  await wrapper.get('[data-sub2api-monitor-group-id="28"]').setValue(true);
  expect(owner.readField('SUB2API_MONITOR_GROUP_IDS')).toBe('16,28');
  await filter.setValue('17');
  expect(wrapper.findAll('[data-sub2api-monitor-group-id]')).toHaveLength(1);
  expect(wrapper.find('[data-sub2api-monitor-group-id="17"]').exists()).toBe(true);
  await filter.setValue('不存在分组');
  expect(wrapper.findAll('[data-sub2api-monitor-group-id]')).toHaveLength(0);
  expect(wrapper.get('[data-sub2api-monitor-group-empty]').text()).toContain('未找到匹配分组');
});

it('upgrades country and 5+ option single-select fields to searchable pickers', async () => {
  const { owner, wrapper } = setup([
    field('REGISTRATION_COUNTRY', '注册主链路', '', { country_codes: ['US', 'JP', 'NA'] }),
    field('ACCOUNT_AT_REFRESH_COUNTRY', '刷新 AT', '', { country_codes: ['US', 'JP', 'NA'] }),
    field('SENTINEL_RS_LOG_LEVEL', '注册主链路', 'info', {
      options: ['trace', 'debug', 'info', 'warn', 'error', 'off'].map((v) => ({ value: v, label: v })),
    }),
    field('BROWSER_LOCALE_PROFILE', '浏览器画像', 'jp', {
      options: [
        { value: 'jp', label: '日本' },
        { value: 'cn', label: '中国' },
        { value: 'us', label: '美国' },
        { value: 'sg', label: '新加坡' },
        { value: 'vn', label: '越南' },
      ],
    }),
  ]);
  await flushPromises();

  await search(wrapper, 'REGISTRATION_COUNTRY');
  const regPicker = wrapper.get('[data-key="REGISTRATION_COUNTRY"]');
  const regMenu = await openPicker(regPicker);
  await regMenu.get('input[type="search"]').setValue('japan');
  expect(regMenu.findAll('[data-choice]')).toHaveLength(1);
  await regMenu.get('[data-choice]').trigger('click');
  expect(owner.readField('REGISTRATION_COUNTRY')).toBe('JP');

  await search(wrapper, 'ACCOUNT_AT_REFRESH_COUNTRY');
  const atPicker = wrapper.get('[data-key="ACCOUNT_AT_REFRESH_COUNTRY"]');
  expect(atPicker.text()).toContain('跟随注册国家');
  const atMenu = await openPicker(atPicker);
  await atMenu.get('input[type="search"]').setValue('na');
  expect(atMenu.findAll('[data-choice]')).toHaveLength(1);
  await atMenu.get('[data-choice]').trigger('click');
  expect(owner.readField('ACCOUNT_AT_REFRESH_COUNTRY')).toBe('NA');
  const reopenedAtMenu = await openPicker(atPicker);
  await reopenedAtMenu.get('input[type="search"]').setValue('跟随');
  await reopenedAtMenu.get('[data-choice]').trigger('click');
  expect(owner.readField('ACCOUNT_AT_REFRESH_COUNTRY')).toBe('');

  await search(wrapper, 'SENTINEL_RS_LOG_LEVEL');
  const logMenu = await openPicker(wrapper.get('[data-key="SENTINEL_RS_LOG_LEVEL"]'));
  await logMenu.get('input[type="search"]').setValue('warn');
  expect(logMenu.findAll('[data-choice]')).toHaveLength(1);
  await logMenu.get('[data-choice]').trigger('click');
  expect(owner.readField('SENTINEL_RS_LOG_LEVEL')).toBe('warn');

  await search(wrapper, 'BROWSER_LOCALE_PROFILE');
  const localeMenu = await openPicker(wrapper.get('[data-key="BROWSER_LOCALE_PROFILE"]'));
  await localeMenu.get('input[type="search"]').setValue('singapore');
  expect(localeMenu.findAll('[data-choice]')).toHaveLength(1);
  await localeMenu.get('[data-choice]').trigger('click');
  expect(owner.readField('BROWSER_LOCALE_PROFILE')).toBe('sg');
});

it('allows selecting multiple registration countries as a comma-separated draft', async () => {
  const { owner, wrapper } = setup([
    field('REGISTRATION_COUNTRY', '注册主链路', 'JP', { country_codes: ['JP', 'US', 'NA'] }),
  ]);
  await flushPromises();

  await search(wrapper, 'REGISTRATION_COUNTRY');
  const menu = await openPicker(wrapper.get('[data-key="REGISTRATION_COUNTRY"]'));
  await menu.get('input[type="search"]').setValue('us');
  await menu.get('input[type="search"]').trigger('keydown', { key: 'Enter' });
  expect(owner.readField('REGISTRATION_COUNTRY')).toBe('JP,US');
  await menu.get('[aria-label="移除 JP"]').trigger('click');
  expect(owner.readField('REGISTRATION_COUNTRY')).toBe('US');
});

it('supports English search, exact 2-letter code pinning, and removable chips on multi-select pickers', async () => {
  const { owner, wrapper } = setup([
    field('PROXY_POOL_COUNTRIES', '代理与网络', ['US'], {
      type: 'list_str_multiline',
      country_codes: ['US', 'FI', 'ID', 'IN', 'JP'],
    }),
    field('ROXY_RANDOM_OS_CHOICES', '浏览器画像', 'Windows', {
      options: [
        { value: 'Windows', label: 'Windows' },
        { value: 'macOS', label: 'macOS' },
        { value: 'Linux', label: 'Linux' },
      ],
    }),
  ]);
  await flushPromises();

  await search(wrapper, 'PROXY_POOL_COUNTRIES');
  const countryMenu = await openPicker(wrapper.get('[data-key="PROXY_POOL_COUNTRIES"]'));
  await countryMenu.get('input[type="search"]').setValue('japan');
  expect(countryMenu.findAll('[data-choice]')).toHaveLength(1);
  await countryMenu.get('input[type="search"]').setValue('in');
  expect(countryMenu.findAll('[data-choice]')[0]!.text()).toContain('IN');
  await countryMenu.get('input[type="search"]').trigger('keydown', { key: 'Enter' });
  expect(owner.readField('PROXY_POOL_COUNTRIES')).toEqual(['US', 'IN']);
  await countryMenu.get('input[type="search"]').trigger('keydown', { key: 'Escape' });

  await search(wrapper, 'ROXY_RANDOM_OS_CHOICES');
  const osMenu = await openPicker(wrapper.get('[data-key="ROXY_RANDOM_OS_CHOICES"]'));
  expect(osMenu.find('[aria-label="移除 Windows"]').exists()).toBe(true);
  await osMenu.get('input[type="search"]').setValue('linux');
  await osMenu.get('input[type="search"]').trigger('keydown', { key: 'Enter' });
  expect(owner.readField('ROXY_RANDOM_OS_CHOICES')).toBe('Windows,Linux');
  await osMenu.get('[aria-label="移除 Windows"]').trigger('click');
  expect(owner.readField('ROXY_RANDOM_OS_CHOICES')).toBe('Linux');
});

it('uses confirm prop or confirmDialog fallback when discarding unsaved config edits', async () => {
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
  const customConfirm = vi.fn().mockResolvedValueOnce(false).mockResolvedValueOnce(true);
  const first = setup([field('REGISTER_NAME', '注册主链路', 'old')], vi.fn(), { confirm: customConfirm });
  await flushPromises();
  await first.wrapper.get('[data-key="REGISTER_NAME"]').setValue('edited');
  const discardButton = () =>
    first.wrapper
      .get('.config-vue-save-actions')
      .findAll('button')
      .find((button) => button.text() === '撤销修改')!;

  await discardButton().trigger('click');
  await flushPromises();
  expect(customConfirm).toHaveBeenCalledWith('确定撤销全部未保存的配置修改？');
  expect(first.owner.readField('REGISTER_NAME')).toBe('edited');

  await discardButton().trigger('click');
  await flushPromises();
  expect(first.owner.readField('REGISTER_NAME')).toBe('old');
  expect(first.owner.dirtyCount.value).toBe(0);

  const fallback = setup([field('REGISTER_NAME', '注册主链路', 'old')]);
  await flushPromises();
  await fallback.wrapper.get('[data-key="REGISTER_NAME"]').setValue('draft');
  const fallbackDiscard = fallback.wrapper
    .get('.config-vue-save-actions')
    .findAll('button')
    .find((button) => button.text() === '撤销修改')!;
  await fallbackDiscard.trigger('click');
  await flushPromises();
  expect(document.body.querySelector('[data-app-confirm-dialog][open]')).not.toBeNull();
  document.body
    .querySelector<HTMLFormElement>('.app-confirm-dialog__form')
    ?.dispatchEvent(new Event('submit', { cancelable: true }));
  await flushPromises();
  expect(fallback.owner.readField('REGISTER_NAME')).toBe('old');
  expect(fallback.owner.dirtyCount.value).toBe(0);
});
