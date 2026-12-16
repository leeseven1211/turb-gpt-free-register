import { isAbort } from '../../api/client';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import { message } from './presentation';

export function readScope(
  state: { loading: boolean; error: string },
  read: (signal: AbortSignal, valid: () => boolean) => Promise<void>,
) {
  const request = useAbortableRequest();
  let active = false,
    disposed = false,
    scheduled = 0,
    timer: ReturnType<typeof setTimeout> | undefined;
  const eligible = () => active && !document.hidden && !disposed;
  function invalidate() {
    scheduled++;
    request.cancel();
    clearTimeout(timer);
    timer = undefined;
    state.loading = false;
  }
  async function refresh() {
    invalidate();
    if (!eligible()) return;
    const current = request.start();
    const valid = () => current.isCurrent() && eligible();
    state.loading = true;
    try {
      await read(current.signal, valid);
      if (valid()) state.error = '';
    } catch (cause) {
      if (valid() && !isAbort(cause)) state.error = message(cause);
    } finally {
      if (current.isCurrent()) current.finish();
      if (valid()) state.loading = false;
    }
  }
  function schedule(delay = 0) {
    invalidate();
    if (!eligible()) return;
    const ticket = scheduled;
    const run = () => {
      if (ticket === scheduled && eligible()) void refresh();
    };
    if (delay) timer = setTimeout(run, delay);
    else queueMicrotask(run);
  }
  return {
    refresh,
    schedule,
    invalidate,
    setActive(value: boolean) {
      if (value === active || disposed) return;
      active = value;
      if (value) void refresh();
      else invalidate();
    },
    dispose() {
      disposed = true;
      invalidate();
    },
  };
}
