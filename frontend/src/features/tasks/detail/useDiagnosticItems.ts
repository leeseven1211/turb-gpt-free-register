import {onBeforeUnmount, ref, watch} from 'vue';
import {tasksApi, type DiagnosticDetailRef, type DiagnosticItemPage} from '../../../api/tasks';

const PAGE_SIZE = 25;

export function useDiagnosticItems(detailRef: () => DiagnosticDetailRef) {
  const opened = ref(false);
  const loading = ref(false);
  const error = ref('');
  const page = ref<DiagnosticItemPage | null>(null);
  let controller: AbortController | null = null;
  let generation = 0;

  async function load(offset = 0) {
    controller?.abort();
    controller = new AbortController();
    const version = ++generation;
    loading.value = true;
    error.value = '';
    try {
      const result = await tasksApi.diagnosticItems(detailRef(), offset, PAGE_SIZE, controller.signal);
      if (version === generation) page.value = result;
    } catch (cause) {
      if (version === generation && !controller.signal.aborted) {
        error.value = cause instanceof Error ? cause.message : '明细读取失败';
      }
    } finally {
      if (version === generation) loading.value = false;
    }
  }

  function setOpen(value: boolean) {
    opened.value = value;
    if (value && !page.value && !loading.value) void load();
  }

  watch(detailRef, () => {
    controller?.abort();
    ++generation;
    page.value = null;
    if (opened.value) void load();
  });
  onBeforeUnmount(() => {
    ++generation;
    controller?.abort();
  });

  return {
    loading, error, page, setOpen,
    retry: () => load(page.value?.offset || 0),
    previous: () => load(Math.max(0, (page.value?.offset || 0) - PAGE_SIZE)),
    next: () => load(page.value?.next_offset || 0),
  };
}
