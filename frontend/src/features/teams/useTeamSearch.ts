import { onBeforeUnmount, ref } from 'vue';

export function useTeamSearch(committed: () => string, commit: (value: string) => void, delayMs = 250) {
  const searchDraft = ref(committed());
  let timer: ReturnType<typeof setTimeout> | undefined;
  let composing = false;

  function cancelPending(): void {
    clearTimeout(timer);
    timer = undefined;
  }

  function submitSearch(event?: KeyboardEvent): void {
    if (composing || event?.isComposing || event?.keyCode === 229) return;
    event?.preventDefault();
    cancelPending();
    const value = searchDraft.value.trim();
    if (value !== committed()) commit(value);
  }

  function setSearchDraft(event: Event): void {
    if (!(event.target instanceof HTMLInputElement)) return;
    searchDraft.value = event.target.value;
    cancelPending();
    if (!composing && !(event as InputEvent).isComposing && searchDraft.value.trim() !== committed()) {
      timer = setTimeout(() => submitSearch(), delayMs);
    }
  }

  function compositionStart(): void {
    composing = true;
    cancelPending();
  }

  function compositionEnd(event: CompositionEvent): void {
    composing = false;
    setSearchDraft(event);
  }

  function flushPendingSearch(): void {
    if (timer !== undefined) submitSearch();
  }

  function resetSearchDraft(value = ''): void {
    cancelPending();
    composing = false;
    searchDraft.value = value;
  }

  onBeforeUnmount(cancelPending);
  return {
    searchDraft,
    setSearchDraft,
    resetSearchDraft,
    submitSearch,
    flushPendingSearch,
    compositionStart,
    compositionEnd,
  };
}
