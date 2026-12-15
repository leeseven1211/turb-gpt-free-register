import { reactive } from 'vue';
import { clampPage, getPageCount } from '../../shared/pagination';
import type { EmailApi } from '../../api/email';
import type {
  EmailIdentity,
  EmailMountDependencies,
  EmailRow,
  InventoryFilters,
  InventoryPage,
  MutationItem,
} from './contracts';
import { deletionWarning, identity, keyOf, message } from './presentation';
import { readScope } from './readScope';
import { BulkMutationPendingError } from '../../api/bulkMutations';
import { confirmDialog } from '../../shared/dialogService';
const emptyFilters: InventoryFilters = { source: 'all', q: '', status: '', usedDate: '', usage: '' };

export function useEmailInventory(api: EmailApi, deps: EmailMountDependencies) {
  const state = reactive({
    items: [] as EmailRow[],
    total: 0,
    page: 1,
    pageSize: 20,
    filters: { ...emptyFilters },
    facets: {} as InventoryPage['facets'],
    selected: new Map<string, EmailIdentity>(),
    loading: false,
    error: '',
    busy: false,
    pendingCommandId: '',
  });
  const confirm = (text: string) => (deps.confirm ? deps.confirm(text) : confirmDialog(text));
  let copyController: AbortController | undefined;
  const scope = readScope(state, async (signal, valid) => {
    for (let correction = 0; correction < 2; correction++) {
      const result = await api.inventory(
        { page: state.page, pageSize: state.pageSize, filters: state.filters },
        signal,
      );
      if (!valid()) return;
      state.total = result.total;
      const pages = getPageCount(state.total, state.pageSize);
      if (state.page > pages) {
        state.page = pages;
        if (!correction) continue;
        throw new Error('列表范围已变化，请刷新后重试');
      }
      state.items = result.items;
      state.facets = result.facets;
      break;
    }
  });
  function updateFilters(patch: Partial<typeof state.filters>) {
    const changed = Object.keys(patch).filter(
      (key) => patch[key as keyof typeof patch] !== state.filters[key as keyof typeof state.filters],
    );
    if (!changed.length) return;
    Object.assign(state.filters, patch);
    state.page = 1;
    if (changed.some((key) => key !== 'q')) state.selected.clear();
    scope.schedule(changed.every((key) => key === 'q') ? 250 : 0);
  }
  function toggle(row: EmailIdentity, checked: boolean) {
    if (checked) state.selected.set(keyOf(row), identity(row));
    else state.selected.delete(keyOf(row));
  }
  function togglePage(checked: boolean) {
    for (const row of state.items) toggle(row, checked);
  }
  async function sharedRefresh() {
    try {
      await deps.onInventoryChanged();
    } catch (cause) {
      deps.notify(`显示刷新失败：${message(cause)}`, { tone: 'warning' });
    }
    await scope.refresh();
  }
  async function write(run: () => Promise<void>) {
    if (state.busy) return;
    state.busy = true;
    try {
      await run();
    } catch (cause) {
      if (cause instanceof Error && cause.name === 'AbortError') return;
      if (cause instanceof BulkMutationPendingError) deps.notify(cause.message, { tone: 'warning' });
      else deps.notify(`操作失败：${message(cause)}`, { tone: 'error' });
    } finally {
      state.busy = false;
      state.pendingCommandId = '';
    }
  }
  const bulkOptions = {
    onAccepted: (result: { command_id?: number | string }) => {
      state.pendingCommandId = String(result.command_id);
    },
  };
  function notifyBatch(summary: string, skipped: MutationItem[] = [], retained = 0) {
    const details = skipped.map((row) => `${row.email}：${row.reason || '未返回具体原因'}`);
    if (retained) details.unshift(`其中 ${retained} 个已保留原租约`);
    deps.notify(`${summary}${skipped.length ? `，跳过 ${skipped.length} 个` : ''}`, {
      tone: skipped.length ? 'warning' : 'success',
      details: details.join('\n'),
    });
  }
  async function bulkDelete() {
    const items = Array.from(state.selected.values(), identity),
      source = state.filters.source;
    if (!items.length || state.busy) return;
    await write(async () => {
      if (!(await confirm(`确定从本地邮箱池移除选中的 ${items.length} 个邮箱吗？\n\n${deletionWarning}`)))
        return;
      const result = await api.bulkDelete({ items, source }, bulkOptions);
      state.pendingCommandId = '';
      const deleted = Array.isArray(result.deleted) ? result.deleted : [];
      const requested = new Set(items.map(keyOf)),
        removed = new Set(deleted.map(keyOf).filter((key) => requested.has(key)));
      for (const key of removed) state.selected.delete(key);
      if (removed.size) {
        state.items = state.items.filter((row) => !removed.has(keyOf(row)));
        state.total = Math.max(0, state.total - removed.size);
      }
      const retained =
        result.lease_retained_count ?? deleted.filter((row) => row.sync?.lease_retained).length;
      notifyBatch(`已删除 ${result.deleted_count ?? removed.size} 个`, result.skipped, retained);
      await sharedRefresh();
    });
  }
  async function bulkStatus(status: string) {
    const items = Array.from(state.selected.values(), identity),
      source = state.filters.source;
    if (!items.length || state.busy) return;
    const label =
      ({ available: '未使用/可用', disabled: '停用', failed: '失败' } as Record<string, string>)[status] ||
      status;
    await write(async () => {
      if (!(await confirm(`确定把选中的 ${items.length} 个邮箱标记为${label}吗？`))) return;
      const result = await api.bulkStatus({ items, status, source, note: `批量标记${label}` }, bulkOptions);
      state.pendingCommandId = '';
      const updated = Array.isArray(result.updated) ? result.updated : [];
      for (const row of updated)
        if (items.some((item) => keyOf(item) === keyOf(row))) state.selected.delete(keyOf(row));
      notifyBatch(`已更新 ${result.updated_count ?? updated.length} 个`, result.skipped);
      await sharedRefresh();
    });
  }
  async function rowAction(row: EmailRow, action: string) {
    const item = identity(row);
    await write(async () => {
      if (action === 'delete') {
        if (!(await confirm(`确定从本地邮箱池移除 ${item.email}？\n\n${deletionWarning}`))) return;
        const result = await api.delete(item);
        if (result.deleted) {
          state.selected.delete(keyOf(item));
          state.items = state.items.filter((row) => keyOf(row) !== keyOf(item));
          state.total = Math.max(0, state.total - 1);
          deps.notify(result.sync?.message || '本地已移除，保留使用历史', { tone: 'success' });
          await sharedRefresh();
        } else
          deps.notify(result.reason ? `未能移除：${result.reason}` : '邮箱未能移除', { tone: 'warning' });
      } else {
        if (['replaced', 'pending_sync'].includes(row.status || '')) return;
        const notes: Record<string, string> = {
          available: '手动恢复可用',
          disabled: '手动停用',
          failed: '手动标记失败',
        };
        if (!notes[action]) return;
        await api.status({ ...item, status: action, note: notes[action] });
        deps.notify(`状态已更新：${item.email}`, { tone: 'success', details: notes[action] });
        await sharedRefresh();
      }
    });
  }
  async function copyRow(row: EmailIdentity) {
    const item = identity(row);
    await write(async () => {
      copyController = new AbortController();
      const signal = copyController.signal;
      const result = await api.secret(item, signal);
      if (signal.aborted) return;
      if (!result.value) throw new Error('对应内容为空');
      await deps.clipboard(result.value);
      deps.notify('已复制');
    });
  }
  async function copyPage() {
    const items = state.items.map(identity);
    if (!items.length) return;
    await write(async () => {
      copyController = new AbortController();
      const signal = copyController.signal;
      const result = await api.secrets(items, signal);
      if (signal.aborted) return;
      const values = (result.values || []).map((row) => row.value).filter(Boolean);
      if (!values.length) throw new Error('当前页没有可复制内容');
      await deps.clipboard(values.join('\n'));
      notifyBatch(`已复制 ${values.length} 个邮箱素材`, result.skipped);
    });
  }
  return {
    state,
    refresh: scope.refresh,
    setActive(value: boolean) {
      if (!value) copyController?.abort();
      scope.setActive(value);
    },
    dispose() {
      copyController?.abort();
      scope.dispose();
    },
    updateFilters,
    toggle,
    togglePage,
    bulkDelete,
    bulkStatus,
    rowAction,
    copyRow,
    copyPage,
    resetFilters() {
      Object.assign(state.filters, emptyFilters);
      state.selected.clear();
      state.page = 1;
      scope.schedule();
    },
    setPage(value: number) {
      if (!Number.isSafeInteger(value)) return;
      state.page = clampPage(value, state.total, state.pageSize);
      scope.schedule();
    },
    setSize(value: number) {
      if (!Number.isSafeInteger(value) || value < 1 || value > 500) return;
      state.pageSize = value;
      state.page = 1;
      scope.schedule();
    },
  };
}
