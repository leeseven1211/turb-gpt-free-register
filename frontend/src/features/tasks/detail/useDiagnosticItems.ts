import { ref, watch } from 'vue';
import { tasksApi, type DiagnosticDetailRef, type DiagnosticItemPage } from '../../../api/tasks';
import { useAbortableRequest } from '../../../shared/useAbortableRequest';

const PAGE_SIZE = 25;

export function useDiagnosticItems(detailRef: () => DiagnosticDetailRef) {
  const opened = ref(false);
  const loading = ref(false);
  const error = ref('');
  const page = ref<DiagnosticItemPage | null>(null);
  const request = useAbortableRequest();

  async function load(offset = 0) {
    const current = request.start();
    loading.value = true;
    error.value = '';
    try {
      const result = await tasksApi.diagnosticItems(detailRef(), offset, PAGE_SIZE, current.signal);
      if (current.isCurrent()) page.value = result;
    } catch (cause) {
      if (current.isCurrent() && !current.signal.aborted) {
        error.value = cause instanceof Error ? cause.message : '明细读取失败';
      }
    } finally {
      if (current.isCurrent()) {
        current.finish();
        loading.value = false;
      }
    }
  }

  function setOpen(value: boolean) {
    opened.value = value;
    if (value && !page.value && !loading.value) void load();
  }

  watch(detailRef, () => {
    request.cancel();
    page.value = null;
    if (opened.value) void load();
  });

  return {
    loading,
    error,
    page,
    setOpen,
    retry: () => load(page.value?.offset || 0),
    previous: () => load(Math.max(0, (page.value?.offset || 0) - PAGE_SIZE)),
    next: () => load(page.value?.next_offset || 0),
  };
}
