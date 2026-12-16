import { getCurrentScope, nextTick, onScopeDispose } from 'vue';
import { getPageCount } from './pagination';

/**
 * 统一页码列表的防抖批处理读取、切页/改每页条数与越界末页校正（仅重读一次）。
 */
export function usePagedListQuery(
  query: { page: number; pageSize: number },
  read: () => Promise<unknown>,
  invalidateRead: () => void,
) {
  let queued: symbol | undefined;
  let prepareRead: (() => void) | undefined;

  function cancel(): void {
    queued = undefined;
    prepareRead = undefined;
  }

  function startRead(silent = false): boolean {
    if (silent && queued) return false;
    prepareRead?.();
    cancel();
    return true;
  }

  function scheduleRead(prepare?: () => void): void {
    if (prepare) prepareRead = prepare;
    if (queued) return;
    invalidateRead();
    const ticket = Symbol();
    queued = ticket;
    void nextTick(() => {
      if (queued !== ticket) return;
      void read();
    });
  }

  async function readPage<Response extends { total: number }>(
    readPageAt: (page: number) => Promise<Response>,
    isCurrent: () => boolean,
    options: { silent?: boolean; clearRows(): void },
  ): Promise<{ response: Response; outOfRange: boolean } | undefined> {
    const { page, pageSize } = query;
    const first = await readPageAt(page);
    if (!isCurrent()) return;
    const lastPage = getPageCount(first.total, pageSize);
    if (page <= lastPage) return { response: first, outOfRange: false };

    query.page = lastPage;
    let response: Response;
    try {
      response = await readPageAt(lastPage);
    } catch (error) {
      if (isCurrent()) {
        if (options.silent) query.page = page;
        else options.clearRows();
      }
      throw error;
    }
    if (!isCurrent()) return;
    const currentLastPage = getPageCount(response.total, pageSize);
    const outOfRange = lastPage > currentLastPage;
    if (outOfRange) query.page = currentLastPage;
    return { response, outOfRange };
  }

  function setPage(page: number): void {
    if (page === query.page) return;
    query.page = page;
    scheduleRead();
  }

  function setSize(pageSize: number): void {
    if (pageSize === query.pageSize) return;
    query.pageSize = pageSize;
    query.page = 1;
    scheduleRead();
  }

  if (getCurrentScope()) onScopeDispose(cancel);
  return { setPage, setSize, scheduleRead, startRead, readPage, cancel };
}
