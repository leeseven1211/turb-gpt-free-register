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
    // 分页控件同步发出页码与条数事件，本轮只读取最后提交的查询。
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
  return { setPage, setSize, cancel };
}
