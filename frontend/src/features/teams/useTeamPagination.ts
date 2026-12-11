import { nextTick, onBeforeUnmount } from 'vue';

export function useTeamPagination(
  query: { page: number; page_size: number },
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
  return { setPage, setSize, scheduleRead, startRead, cancel };
}
