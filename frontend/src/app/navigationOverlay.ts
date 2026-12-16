export function containVerticalScroll(el: HTMLElement | null | undefined): void {
  if (!el || el.dataset.scrollContained === '1') return;
  el.dataset.scrollContained = '1';
  el.addEventListener(
    'wheel',
    (event: WheelEvent) => {
      const overflowY = getComputedStyle(el).overflowY;
      if (overflowY !== 'auto' && overflowY !== 'scroll') return;
      const canScroll = el.scrollHeight > el.clientHeight + 1;
      const atTop = el.scrollTop <= 0;
      const atBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 1;
      if (!canScroll || (event.deltaY < 0 && atTop) || (event.deltaY > 0 && atBottom)) {
        event.preventDefault();
      }
    },
    { passive: false },
  );
}

export function lockSidebarScroll(doc: Document, win: Window): () => void {
  const { body, documentElement: root } = doc;
  const x = win.scrollX || 0;
  const y = Math.max(0, win.scrollY || root.scrollTop || 0);
  const restore: Array<() => void> = [];
  const lock = (element: HTMLElement, name: string, value: string) => {
    const { style } = element;
    const before = style.getPropertyValue(name);
    const priority = style.getPropertyPriority(name);
    style.setProperty(name, value);
    const applied = style.getPropertyValue(name);
    restore.push(() => {
      if (style.getPropertyValue(name) === applied) style.setProperty(name, before, priority);
    });
  };
  lock(root, 'overflow', 'hidden');
  lock(body, 'position', 'fixed');
  lock(body, 'top', `${-y}px`);
  lock(body, 'width', '100%');
  lock(body, 'overflow', 'hidden');
  const scrim = doc.getElementById('sidebarScrim');
  if (scrim) lock(scrim, 'touch-action', 'none');
  return () => {
    restore.forEach((reset) => reset());
    win.scrollTo(x, y);
  };
}

export function createOverlayManager(options: {
  doc: Document;
  win: Window & { navigation?: { canGoBack?: boolean } };
  historyKey: string;
  isHistoryBound: () => boolean;
  onRecordHistory: (mode: 'push' | 'replace') => void;
  onUpdateBackButton: () => void;
}) {
  const { doc, win, historyKey } = options;
  const mobileViewport = win.matchMedia?.('(max-width: 860px)');
  let overlay: { hash: string; index: unknown } | null = null;
  let pendingReturn: { mode?: 'push' | 'replace' } | null = null;

  function isOverlayEntry(): boolean {
    const state = win.history.state as Record<string, unknown> | null;
    return Boolean(state?.[historyKey]) && state?.gptConsoleNavOverlay === win.location.hash;
  }

  function isMobileViewport(): boolean {
    return Boolean(mobileViewport?.matches);
  }

  function cancelChoiceDialog(): boolean {
    const choice = doc.querySelector('dialog.choice-sheet[open]');
    if (!choice) return false;
    choice.dispatchEvent(new Event('cancel', { cancelable: true }));
    return true;
  }

  function beginOverlay(): void {
    if (!options.isHistoryBound() || !isMobileViewport() || pendingReturn) return;
    if (!(win.history.state as Record<string, unknown> | null)?.[historyKey]) {
      options.onRecordHistory('replace');
    }
    if (!isOverlayEntry()) {
      win.history.pushState(
        { ...(win.history.state as Record<string, unknown> | null), gptConsoleNavOverlay: win.location.hash },
        '',
        win.location.hash,
      );
    }
    overlay = {
      hash: win.location.hash,
      index: (win.history.state as Record<string, unknown> | null)?.gptConsoleNavIndex,
    };
    options.onUpdateBackButton();
  }

  function returnFromOverlay(mode?: 'push' | 'replace'): void {
    if (pendingReturn || !isOverlayEntry()) return;
    if (win.history.length <= 1 || win.navigation?.canGoBack === false) {
      const state: Record<string, unknown> = {
        ...((win.history.state as Record<string, unknown> | null) || {}),
        gptConsoleNavIndex: 0,
      };
      delete state.gptConsoleNavOverlay;
      win.history.replaceState(state, '');
      overlay = null;
      if (mode) options.onRecordHistory(mode);
      options.onUpdateBackButton();
      return;
    }
    overlay = {
      hash: win.location.hash,
      index: (win.history.state as Record<string, unknown> | null)?.gptConsoleNavIndex,
    };
    pendingReturn = { mode };
    options.onUpdateBackButton();
    win.history.back();
  }

  function syncOverlay(): void {
    const hasDialog = Boolean(doc.querySelector('dialog.tc-detail-dialog[open], dialog.choice-sheet[open]'));
    if (isMobileViewport() && (doc.body.classList.contains('sidebar-open') || hasDialog)) {
      beginOverlay();
    } else {
      returnFromOverlay();
    }
  }

  function consumeOverlaySnapshot() {
    const prev = overlay;
    const pending = pendingReturn;
    overlay = null;
    pendingReturn = null;
    return { prev, pending };
  }

  return {
    mobileViewport,
    isMobileViewport,
    isOverlayEntry,
    hasPendingReturn: () => Boolean(pendingReturn),
    setPendingMode: (mode: 'push' | 'replace') => {
      if (pendingReturn) pendingReturn.mode = mode;
    },
    clearOverlay: () => {
      overlay = null;
    },
    cancelChoiceDialog,
    beginOverlay,
    returnFromOverlay,
    syncOverlay,
    consumeOverlaySnapshot,
  };
}

export function bindOverlayListeners(options: {
  doc: Document;
  win: Window;
  mobileViewport?: MediaQueryList;
  onPopState: () => void;
  onExitMobile: () => void;
  onSyncOverlay: () => void;
}): () => void {
  const { doc, win, mobileViewport, onPopState, onExitMobile, onSyncOverlay } = options;
  const onViewportChange = () => {
    if (!mobileViewport?.matches) onExitMobile();
    onSyncOverlay();
  };
  win.addEventListener('popstate', onPopState);
  mobileViewport?.addEventListener?.('change', onViewportChange);
  const observer = new MutationObserver((records) => {
    if (
      records.some((record) =>
        (record.target as Element).matches?.('dialog.tc-detail-dialog, dialog.choice-sheet'),
      )
    ) {
      onSyncOverlay();
    }
  });
  observer.observe(doc.body, { subtree: true, attributes: true, attributeFilter: ['open'] });
  return () => {
    win.removeEventListener('popstate', onPopState);
    mobileViewport?.removeEventListener?.('change', onViewportChange);
    observer.disconnect();
  };
}
