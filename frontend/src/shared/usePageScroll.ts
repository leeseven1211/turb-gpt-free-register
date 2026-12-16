import { ref, watch } from 'vue';

// 只在当前列表换页时回顶。不能观察 items 或加载状态，静默刷新也会改变它们。
export function usePageScroll(pageKey?: () => string) {
  const pager = ref<HTMLElement>();
  function toStart() {
    const el = pager.value;
    if (!el) return;
    const viewport = siblingViewport(el);
    if (!viewport) return;
    viewport.scrollTop = 0;
    // 部分列表在横屏下改为滚动外层，此时表格本身没有滚动距离。
    if (viewport.getBoundingClientRect().top < 0 || viewport.closest('[data-list-outer]')?.scrollTop) {
      const outer = viewport.closest<HTMLElement>('[data-list-outer]');
      if (outer && outer.scrollHeight > outer.clientHeight) {
        outer.scrollTop = 0;
      } else if (viewport.getBoundingClientRect().top < 0) {
        viewport.scrollIntoView?.({ block: 'start', inline: 'nearest' });
      }
    }
  }
  if (pageKey) watch(pageKey, toStart, { flush: 'post' });
  return { pager, toStart };
}

function siblingViewport(pager: HTMLElement): HTMLElement | undefined {
  for (let node = pager.previousElementSibling; node; node = node.previousElementSibling) {
    if (node.matches('nav.list-pagination, nav.cursor-pagination')) break;
    if (node.matches('[data-list-scroll], .ui-table-scroll')) return node as HTMLElement;
    const inner = node.querySelector<HTMLElement>('[data-list-scroll], .ui-table-scroll');
    if (inner) return inner;
  }
}
