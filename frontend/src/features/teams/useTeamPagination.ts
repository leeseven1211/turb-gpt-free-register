import { nextTick, onBeforeUnmount } from 'vue';
import { getPageCount } from '../../shared/pagination';

export const TEAM_PAGE_CHANGED_MESSAGE = '列表结果已变化，请刷新后重试。';

export function useTeamPagination(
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
    // 恢复时优先执行有分面的读取，先提交待定查询再构建参数。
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
    // 同轮的分页与搜索提交共用最后一次已生效查询。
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

  onBeforeUnmount(cancel);
  return { setPage, setSize, scheduleRead, startRead, readPage, cancel };
}
