import { reactive } from 'vue';
import type { AccountImportApi, AccountImportReceipt } from '../../api/accounts';
import type { NotifyFn } from '../../shared/toast';

export interface AccountManualImportDependencies {
  refresh(): Promise<void | boolean> | void;
  notify?: NotifyFn;
}

export function useAccountManualImport(api: AccountImportApi, deps: AccountManualImportDependencies) {
  const state = reactive({
    open: false,
    text: '',
    busy: false,
    error: '',
    result: null as AccountImportReceipt | null,
  });
  let active = false,
    disposed = false,
    generation = 0;

  function reset() {
    ++generation;
    state.text = '';
    state.error = '';
    state.result = null;
  }
  function update(text: string) {
    ++generation;
    state.text = text;
    state.error = '';
    state.result = null;
  }
  async function submit() {
    if (disposed || state.busy) return;
    const text = state.text;
    if (!text.trim()) {
      state.error = '请粘贴要导入的账号';
      return;
    }
    if (!active || document.hidden || !state.open) return;
    state.busy = true;
    state.error = '';
    const ticket = generation;
    try {
      const result = await api.importAccounts(text);
      if (disposed || ticket !== generation) return;
      state.result = result;
      state.text = '';
      const summary = `账号导入完成：新增 ${result.imported_count} 个，跳过 ${result.duplicate_count} 个，无效 ${result.invalid_count} 行`;
      let refreshError = '';
      try {
        const refreshed = await deps.refresh();
        if (refreshed === false) refreshError = '账号列表刷新失败';
      } catch (cause) {
        const detail = cause instanceof Error ? cause.message : '未知原因';
        refreshError = `账号列表刷新失败：${detail}`;
      }
      const hasWarnings = Boolean(refreshError) || result.duplicate_count > 0 || result.invalid_count > 0;
      deps.notify?.(refreshError ? `${summary}；${refreshError}` : summary, {
        tone: hasWarnings ? 'warning' : 'success',
      });
    } catch (cause) {
      if (disposed) return;
      state.error = cause instanceof Error ? cause.message : '账号导入失败，请稍后重试';
    } finally {
      state.busy = false;
    }
  }
  function open() {
    if (disposed) return;
    reset();
    state.open = true;
  }
  function close() {
    state.open = false;
    reset();
  }
  function setActive(value: boolean) {
    active = value;
    if (!value) close();
  }
  function dispose() {
    disposed = true;
    close();
  }
  return { state, update, submit, open, close, setActive, dispose };
}
