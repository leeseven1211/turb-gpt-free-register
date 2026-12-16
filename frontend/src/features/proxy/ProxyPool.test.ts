import { mount } from '@vue/test-utils';
import { afterEach, expect, it } from 'vitest';
import ProxyPool from './ProxyPool.vue';
import { fixturePool } from '../../../tests/support/proxy/fixtures';

const wrappers: ReturnType<typeof mount>[] = [];
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
});

it('库存分页重置纵向滚动，同页刷新保留滚动，空快照回到第一页', async () => {
  const items = Array.from({ length: 55 }, (_, index) => ({
    ...fixturePool.items![0],
    resource_id: `inventory-${index + 1}`,
  }));
  const wrapper = mount(ProxyPool, { props: { pool: { ...fixturePool, items }, loading: false } });
  wrappers.push(wrapper);
  const pager = wrapper.get('[aria-label="代理池库存分页"]');
  const scroll = wrapper.get('[data-proxy-table="pool"]').element.parentElement!;

  scroll.scrollTop = 120;
  scroll.scrollLeft = 80;
  await pager.get('.list-pagination__next').trigger('click');
  expect(scroll.scrollTop).toBe(0);
  expect(scroll.scrollLeft).toBe(80);

  scroll.scrollTop = 120;
  await wrapper.setProps({ pool: { ...fixturePool, items: [...items] } });
  expect(scroll.scrollTop).toBe(120);
  expect(scroll.scrollLeft).toBe(80);

  await pager.get('select').setValue('50');
  expect(pager.get('[aria-current="page"]').text()).toBe('1');
  expect(scroll.scrollTop).toBe(0);
  expect(scroll.scrollLeft).toBe(80);

  await pager.get('.list-pagination__next').trigger('click');
  scroll.scrollTop = 120;
  await wrapper.setProps({ pool: { ...fixturePool, items: [] } });
  expect(pager.get('[aria-current="page"]').text()).toBe('1');
  expect(wrapper.get('[data-proxy-table="pool"]').text()).toContain('暂无脱敏库存');
  expect(scroll.scrollTop).toBe(0);
  expect(scroll.scrollLeft).toBe(80);
  expect(wrapper.emitted('refresh')).toBeUndefined();
});
