import { nextTick, onBeforeUnmount } from 'vue';

export function useTeamPagination(
  query: { page: number; page_size: number },
  read: () => Promise<unknown>,
  invalidateRead: () => void,
) {
  let queued: symbol | undefined;

  function cancel(): void {
    queued = undefined;
  }

  function scheduleRead(): void {
    if (queued) return;
    invalidateRead();
    const ticket = Symbol();
    queued = ticket;
    // 同轮的分页与搜索提交共用最后一次已生效查询。
    void nextTick(() => {
      if (queued !== ticket) return;
      queued = undefined;
      void read();
    });
  }

  function setPage(page: number): void {
    if (page === query.page) return;
    query.page = page;
    scheduleRead();
  }

  function setSize(pageSize: number): void {
    if (pageSize === query.page_size) return;
    query.page_size = pageSize;
    query.page = 1;
    scheduleRead();
  }

  onBeforeUnmount(cancel);
  return { setPage, setSize, scheduleRead, cancel };
}
