import { afterEach, expect, it, vi } from 'vitest';
import { DOMWrapper, flushPromises, mount } from '@vue/test-utils';
import ConfigField from './ConfigField.vue';
import { createConfigDraft } from './useConfigDraft';
import type { ConfigApi, ConfigField as Field } from './contracts';

const disposers: (() => void)[] = [];
afterEach(() => disposers.splice(0).forEach((dispose) => dispose()));

function setup(countries: string[]) {
  const field: Field = {
    key: 'PLAN_CHECK_COUNTRIES',
    type: 'list_str_multiline',
    group: '代理与网络',
    label: '独立查套餐国家列表',
    value: countries,
    country_codes: ['JP', 'US', 'NA'],
  };
  const api: ConfigApi = {
    getSchema: vi.fn(async () => [field]),
    save: vi.fn(async (updates) => ({ ok: true, updated: Object.keys(updates), reloaded: true })),
    invalidate: vi.fn(),
  };
  const owner = createConfigDraft({ api, initialFields: [field] });
  const wrapper = mount(ConfigField, { props: { owner, field }, attachTo: document.body });
  disposers.push(() => {
    wrapper.unmount();
    owner.dispose();
  });
  return { owner, api, wrapper };
}

async function openPicker(wrapper: ReturnType<typeof mount>) {
  await wrapper.get('[data-key="PLAN_CHECK_COUNTRIES"]').trigger('click');
  await flushPromises();
  return new DOMWrapper(document.body).get('.config-vue-picker-menu');
}

it('从指定国家切换到跟随注册国家时清空并保存列表', async () => {
  const { owner, api, wrapper } = setup(['JP', 'US']);
  const menu = await openPicker(wrapper);
  await menu.get('input[type="search"]').setValue('跟随注册');
  expect(menu.findAll('[data-choice]')).toHaveLength(1);
  await menu.get('[data-choice]').trigger('click');

  expect(owner.readField('PLAN_CHECK_COUNTRIES')).toEqual([]);
  expect(wrapper.get('[data-key="PLAN_CHECK_COUNTRIES"]').text()).toBe('跟随注册国家');
  expect(menu.get('[data-choice]').attributes('aria-pressed')).toBe('true');
  await owner.saveAll();
  expect(api.save).toHaveBeenCalledExactlyOnceWith({ PLAN_CHECK_COUNTRIES: [] });
  expect(owner.isDirty('PLAN_CHECK_COUNTRIES')).toBe(false);
});

it('跟随注册国家与指定国家互斥，保留多国选择顺序和纳米比亚', async () => {
  const { owner, wrapper } = setup([]);
  expect(wrapper.get('[data-key="PLAN_CHECK_COUNTRIES"]').text()).toBe('跟随注册国家');
  const menu = await openPicker(wrapper);
  const search = menu.get('input[type="search"]');
  await search.setValue('跟随注册');
  expect(menu.get('[data-choice]').attributes('aria-pressed')).toBe('true');

  await search.setValue('na');
  await search.trigger('keydown', { key: 'Enter' });
  await search.setValue('jp');
  await search.trigger('keydown', { key: 'Enter' });
  expect(owner.readField('PLAN_CHECK_COUNTRIES')).toEqual(['NA', 'JP']);

  await search.setValue('跟随注册');
  expect(menu.get('[data-choice]').attributes('aria-pressed')).toBe('false');
  await search.trigger('keydown', { key: 'Enter' });
  expect(owner.readField('PLAN_CHECK_COUNTRIES')).toEqual([]);
  expect(menu.get('[data-choice]').attributes('aria-pressed')).toBe('true');
  await menu.get('[data-choice]').trigger('click');
  expect(owner.readField('PLAN_CHECK_COUNTRIES')).toEqual([]);
});
