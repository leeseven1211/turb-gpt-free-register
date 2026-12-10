import { computed, ref, watch } from 'vue';
import { getPageCount } from '../../shared/pagination';
import type { ProxyRow } from './contracts';

export function useProxyPoolPagination(getInventory: () => readonly ProxyRow[]) {
  const inventory = computed(getInventory);
  const page = ref(1);
  const pageSize = ref(20);
  const lastPage = computed(() => getPageCount(inventory.value.length, pageSize.value));
  const pageStart = computed(() => (page.value - 1) * pageSize.value);
  const visibleInventory = computed(() =>
    inventory.value.slice(pageStart.value, pageStart.value + pageSize.value),
  );

  watch(lastPage, (last) => {
    if (page.value > last) page.value = last;
  });

  return { inventory, page, pageSize, pageStart, visibleInventory };
}
