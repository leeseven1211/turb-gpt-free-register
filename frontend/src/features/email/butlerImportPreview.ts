import { isAbort } from '../../api/client';
import type { EmailApi } from '../../api/email';
import type { ButlerFilters, ButlerPreview, ButlerRequest, ButlerBatch } from './contracts';
import { providers } from './butlerLabels';
import { message } from './presentation';

export interface ButlerPreviewState {
  open: boolean;
  filters: ButlerFilters;
  providers: Array<{ value: string; label: string }>;
  preview: ButlerPreview | null;
  request: ButlerRequest | null;
  batch: ButlerBatch | null;
  busy: boolean;
  previewing: boolean;
  error: string;
  storageError: boolean;
}

export function createButlerPreviewController(
  api: EmailApi,
  state: ButlerPreviewState,
  eligible: () => boolean,
  onOpenWithBatch: () => Promise<void>,
) {
  let previewVersion = 0;
  let previewController: AbortController | undefined;
  let optionsController: AbortController | undefined;
  let previewTimer: ReturnType<typeof setTimeout> | undefined;

  function invalidatePreview() {
    previewVersion++;
    previewController?.abort();
    optionsController?.abort();
    clearTimeout(previewTimer);
    state.preview = null;
    state.previewing = false;
  }

  async function preview() {
    if (!eligible() || !state.open || state.request || state.busy) return;
    const filters = { ...state.filters };
    invalidatePreview();
    state.error = '';
    if (!providers.some((row) => row.value === filters.provider)) {
      state.error = '请选择支持的邮箱来源';
      return;
    }
    if (!Number.isSafeInteger(filters.count) || filters.count < 1) {
      state.error = '数量须为大于0的整数';
      return;
    }
    const ticket = previewVersion;
    previewController = new AbortController();
    state.previewing = true;
    try {
      const data = await api.butlerPreview(filters, previewController.signal);
      if (
        ticket !== previewVersion ||
        !eligible() ||
        !state.open ||
        JSON.stringify(filters) !== JSON.stringify(state.filters)
      )
        return;
      if (!data.preview_token) throw new Error('可用数量查询未返回有效结果，请刷新数量');
      state.preview = { ...data, filters };
      if (!data.selected)
        state.error =
          '当前没有可用于 OpenAI 的邮箱，请在 Butler 按目标服务核对来源状态、历史占用和冷却限制后刷新数量。';
    } catch (cause) {
      if (ticket === previewVersion && !isAbort(cause)) state.error = `查询可用数量失败：${message(cause)}`;
    } finally {
      if (ticket === previewVersion) state.previewing = false;
    }
  }

  function changeFilters(patch: Partial<ButlerFilters>) {
    if (state.request) return;
    Object.assign(state.filters, patch);
    invalidatePreview();
    state.error = '';
    if (eligible() && state.open) previewTimer = setTimeout(() => void preview(), 400);
  }

  async function open() {
    state.open = true;
    if (state.storageError) return;
    if (state.batch) {
      await onOpenWithBatch();
      return;
    }
    if (state.request) {
      state.error = '上次导入未收到响应，请重试原请求恢复结果。';
      return;
    }
    if (!eligible()) return;
    optionsController = new AbortController();
    const ticket = previewVersion;
    try {
      const data = await api.options(optionsController.signal);
      if (ticket !== previewVersion || !eligible() || !state.open) return;
      if (data.providers?.length) state.providers = data.providers;
    } catch (cause) {
      if (ticket === previewVersion && !isAbort(cause)) state.error = `读取导入选项失败：${message(cause)}`;
    }
    if (ticket === previewVersion) await preview();
  }

  function close() {
    state.open = false;
    invalidatePreview();
  }

  return { invalidatePreview, preview, changeFilters, open, close };
}
