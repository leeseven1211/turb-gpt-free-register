import { mount } from '@vue/test-utils';
import { nextTick } from 'vue';
import { afterEach, describe, expect, it, vi } from 'vitest';
import MobileListTools from './MobileListTools.vue';
import FilterRadio from './FilterRadio.vue';
import ListPagination from './ListPagination.vue';

afterEach(() => {
  vi.unstubAllGlobals();
  document.body.replaceChildren();
});

describe('手机列表与共享筛选', () => {
  it('窄屏复用半选和禁用状态，宽屏移除多余入口', async () => {
    const media = { matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() };
    vi.stubGlobal('matchMedia', () => media);
    const w = mount(MobileListTools, {
      props: { label: '本页', indeterminate: true },
      slots: { default: '筛选' },
    });
    expect(w.get<HTMLInputElement>('input').element.indeterminate).toBe(true);
    await w.get('input').setValue(true);
    expect(w.emitted('change')).toEqual([[true]]);
    await w.setProps({ disabled: true });
    expect(w.get<HTMLInputElement>('input').element.disabled).toBe(true);
    media.matches = false;
    media.addEventListener.mock.calls[0]![1]();
    await nextTick();
    expect(w.find('input').exists()).toBe(false);
    expect(w.text()).not.toContain('筛选');
    w.unmount();
    expect(media.removeEventListener).toHaveBeenCalled();
  });
  it('点文字提交一次再关闭，键盘选择只更新值', async () => {
    const w = mount(FilterRadio, {
      attachTo: document.body,
      props: { value: 'paused', label: '暂停', name: 'status', checked: false },
    });
    w.get('span').element.dispatchEvent(new MouseEvent('click', { detail: 1, bubbles: true }));
    expect(w.emitted('change')).toEqual([['paused']]);
    await nextTick();
    await w.get('input').trigger('change');
    expect(w.emitted('change')).toHaveLength(2);
    w.unmount();
    const x = mount(FilterRadio, {
      attachTo: document.body,
      props: { value: 'ready', label: '就绪', name: 'status', checked: false },
    });
    x.get('input').element.dispatchEvent(new MouseEvent('click', { detail: 1, bubbles: true }));
    await nextTick();
    expect(x.emitted('change')).toEqual([['ready']]);
    expect(x.emitted('done')).toHaveLength(1);
    x.unmount();
  });
  it('仅所属表格随页码或页容量回顶，同页后台刷新不动', async () => {
    const w = mount({
      components: { ListPagination },
      data: () => ({ page: 1, total: 99, size: 20 }),
      template: `<div>
      <div class="ui-table-scroll"></div><div class="ui-table-scroll"></div>
      <ListPagination :page="page" :size="size" :total="total"/></div>`,
    });
    const [other, current] = w.findAll<HTMLElement>('.ui-table-scroll').map((x) => x.element);
    other!.scrollTop = 50;
    current!.scrollTop = 90;
    await w.setData({ total: 100 });
    expect(current!.scrollTop).toBe(90);
    await w.setData({ page: 2 });
    expect(current!.scrollTop).toBe(0);
    expect(other!.scrollTop).toBe(50);
    current!.scrollTop = 60;
    await w.setData({ size: 30 });
    expect(current!.scrollTop).toBe(0);
    w.unmount();
  });
});
