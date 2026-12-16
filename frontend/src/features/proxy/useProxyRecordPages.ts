import { reactive } from 'vue';
import { clampPage } from '../../shared/pagination';
import type { ProxyPage, ProxyQuery, ProxyRecordView, ProxyRow } from './contracts';

export const proxyRecordViews: ProxyRecordView[] = ['current', 'history', 'traffic'];
const newPage = () => ({
  page: 1,
  size: 20,
  total: 0,
  state: 'all',
  items: [] as ProxyRow[],
  aggregate: undefined as ProxyPage['aggregate'],
});

/** 只持有三表分页与已接受的快照，请求调度由外层负责。 */
export function useProxyRecordPages(filters: Pick<ProxyQuery, 'window' | 'purpose' | 'search'>) {
  const pages = reactive({ current: newPage(), history: newPage(), traffic: newPage() });
  const scrollRevision = reactive({ current: 0, history: 0, traffic: 0 });
  const pendingScroll = new Set<ProxyRecordView>();

  function query(name: ProxyRecordView): ProxyQuery {
    const state = pages[name];
    return {
      page: state.page,
      size: state.size,
      window: filters.window,
      purpose: name === 'traffic' ? 'all' : filters.purpose,
      state: state.state,
      search: filters.search,
    };
  }

  function resolvePage(name: ProxyRecordView, value: number) {
    const state = pages[name];
    return clampPage(Math.floor(value), state.total, state.size);
  }

  function setPage(name: ProxyRecordView, value: number) {
    pages[name].page = value;
    pendingScroll.add(name);
  }

  function setState(name: ProxyRecordView, value: string) {
    pages[name].state = value;
    setPage(name, 1);
  }

  function setSize(name: ProxyRecordView, value: number) {
    pages[name].size = value;
    setPage(name, 1);
  }

  function reset(clearState = false) {
    proxyRecordViews.forEach((name) => {
      if (clearState) pages[name].state = 'all';
      setPage(name, 1);
    });
  }

  function apply(name: ProxyRecordView, value: { result: ProxyPage; page: number }) {
    Object.assign(pages[name], {
      items: value.result.items,
      total: value.result.total,
      page: value.page,
      aggregate: value.result.aggregate,
    });
    if (pendingScroll.delete(name)) scrollRevision[name]++;
  }

  return {
    pages,
    scrollRevision,
    pendingScroll,
    query,
    resolvePage,
    setPage,
    setState,
    setSize,
    reset,
    apply,
  };
}
