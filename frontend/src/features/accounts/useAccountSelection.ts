import { computed, shallowRef, type Ref } from 'vue';
import type { AccountQuerySpec } from './queryAdapter';
import {
  idOf,
  snapshot,
  type AccountActionContext,
  type AccountSelectionSnapshot,
  type AccountViewRow,
} from './accountListModel';

export function useAccountSelection(state: {
  query: Ref<AccountQuerySpec>;
  items: Ref<AccountViewRow[]>;
  stale: Ref<boolean>;
  invalidSearch: Ref<boolean>;
  isDisposed(): boolean;
}) {
  const { query, items, stale, invalidSearch, isDisposed } = state;
  const selected = shallowRef<ReadonlySet<string>>(new Set());
  const selectedEmails = shallowRef<Readonly<Record<string, string>>>({});
  let selectionGeneration = 0;
  const pageSelected = computed(
    () => items.value.length > 0 && items.value.every((row) => selected.value.has(String(row.id))),
  );
  const pageIndeterminate = computed(
    () => !pageSelected.value && items.value.some((row) => selected.value.has(String(row.id))),
  );
  function clearSelection() {
    selected.value = new Set();
    selectedEmails.value = {};
    ++selectionGeneration;
  }
  function toggle(accountId: string, checked: boolean) {
    if (isDisposed()) return;
    if (checked && (stale.value || invalidSearch.value)) throw new Error('当前筛选结果尚未加载');
    const id = idOf(accountId),
      row = items.value.find((item) => String(item.id) === id);
    if (checked && !row) throw new Error('账号不在当前页');
    const ids = new Set(selected.value),
      emails = { ...selectedEmails.value };
    if (checked) {
      ids.add(id);
      if (row?.email?.trim()) emails[id] = row.email;
      else delete emails[id];
    } else {
      ids.delete(id);
      delete emails[id];
    }
    selected.value = ids;
    selectedEmails.value = emails;
    ++selectionGeneration;
  }
  function togglePage(checked: boolean) {
    for (const row of items.value) toggle(String(row.id), checked);
  }
  function removeAcknowledgedSelection(ids: readonly string[]) {
    for (const id of ids) toggle(id, false);
  }
  function getAccountSelectionSnapshot(
    options: { ids?: readonly string[]; requireEmails?: boolean } = {},
  ): AccountSelectionSnapshot {
    const ids = [...new Set((options.ids ?? [...selected.value]).map(idOf))],
      emails: Record<string, string> = {};
    const currentRows = new Map(items.value.map((row) => [String(row.id), row]));
    for (const id of ids) {
      // A present row is authoritative even when its email is missing.
      const email = currentRows.has(id) ? currentRows.get(id)?.email : selectedEmails.value[id];
      if (email) emails[id] = email;
    }
    if (options.requireEmails && (ids.length > 500 || ids.some((id) => !emails[id]?.trim()))) {
      throw new Error(ids.length > 500 ? '一次最多处理 500 个账号' : '账号邮箱快照不完整，请刷新后重新选择');
    }
    return snapshot({
      query: query.value,
      ids,
      expectedEmails: emails,
      created_at: new Date().toISOString(),
      source: 'accounts' as const,
      generation: selectionGeneration,
    });
  }
  function getActionContext(
    options: { ids?: readonly string[]; requireEmails?: boolean } = {},
  ): AccountActionContext {
    const value = getAccountSelectionSnapshot(options),
      ids = new Set(value.ids);
    return snapshot({
      accountIds: value.ids,
      expectedEmails: value.expectedEmails,
      querySnapshot: value.query,
      archived: value.query.archived,
      rowHints: items.value.filter((row) => ids.has(String(row.id))),
    });
  }
  function getRowSnapshot(accountId: string): AccountViewRow | undefined {
    const row = items.value.find((item) => String(item.id) === accountId);
    return row ? snapshot(row) : undefined;
  }
  return {
    selected,
    selectedEmails,
    pageSelected,
    pageIndeterminate,
    clearSelection,
    toggle,
    togglePage,
    removeAcknowledgedSelection,
    getAccountSelectionSnapshot,
    getActionContext,
    getRowSnapshot,
  };
}
