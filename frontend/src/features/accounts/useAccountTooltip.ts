import { onScopeDispose } from 'vue';
import type { AccountViewRow, useAccounts } from './useAccounts';
import { buildPromotionCellModel } from './accountPromotionDisplay';
import { useAbortableRequest } from '../../shared/useAbortableRequest';

type PlanDetailsLease = ReturnType<ReturnType<typeof useAccounts>['openPlanDetailsConsumer']>;

export interface AccountTooltipSource {
  getRowSnapshot(id: string): AccountViewRow | undefined;
  openPlanDetailsConsumer(id: string): PlanDetailsLease;
}

const TOOLTIP_SELECTOR =
  '.accounts-table-v2 .col-plan [data-accounts-tooltip], .accounts-table-v2 .col-quota [data-accounts-tooltip], .accounts-table-v2 .col-trial [data-accounts-tooltip]';

function copySnapshot(value: AccountViewRow): Record<string, unknown> {
  return JSON.parse(JSON.stringify(value)) as Record<string, unknown>;
}

function parseDetailsResult(result: unknown, id: string): Record<string, unknown> {
  const rec = result && typeof result === 'object' ? (result as Record<string, unknown>) : null;
  const item =
    rec?.item && typeof rec.item === 'object' && !Array.isArray(rec.item)
      ? (rec.item as Record<string, unknown>)
      : null;
  if (
    !rec ||
    String(rec.accountId) !== String(id) ||
    !item ||
    (item.id != null && String(item.id) !== String(id))
  ) {
    throw new Error('账号详情响应不匹配');
  }
  return JSON.parse(JSON.stringify(item)) as Record<string, unknown>;
}

/** 托管账号列表套餐/额度/优惠浮窗的悬停、聚焦、滚轮重定位与异步详情补充。 */
export function useAccountTooltip(source: AccountTooltipSource) {
  const detailsRequest = useAbortableRequest();
  let node: HTMLDivElement | null = null;
  let activeTarget: HTMLElement | null = null;
  let previousDescription: string | null = null;
  let hideTimer: ReturnType<typeof setTimeout> | undefined;
  let activeSession: {
    target: HTMLElement;
    message: string;
    lease: PlanDetailsLease | null;
    generation: number;
  } | null = null;
  let generation = 0;

  function hide(): void {
    clearTimeout(hideTimer);
    const session = activeSession;
    activeSession = null;
    generation += 1;
    detailsRequest.cancel();
    session?.lease?.release();
    if (node) {
      node.classList.remove('show');
      node.hidden = true;
    }
    if (activeTarget) {
      if (previousDescription == null) activeTarget.removeAttribute('aria-describedby');
      else activeTarget.setAttribute('aria-describedby', previousDescription);
    }
    activeTarget = null;
    previousDescription = null;
  }

  function close(): void {
    const target = activeTarget;
    const focused = node?.contains(document.activeElement);
    hide();
    if (focused && target?.isConnected) target.focus?.({ preventScroll: true });
  }

  function sync(): void {
    if (activeTarget && !activeTarget.isConnected) hide();
  }

  function isCurrent(session: typeof activeSession): boolean {
    sync();
    return Boolean(
      session &&
      activeSession === session &&
      session.generation === generation &&
      activeTarget === session.target &&
      session.target.isConnected,
    );
  }

  function scheduleHide(): void {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => {
      if (node?.matches(':hover') || node?.contains(document.activeElement)) return;
      hide();
    }, 150);
  }

  function loadDetails(target: HTMLElement): void {
    const cell = target.closest('.col-trial');
    const rowEl = target.closest('tr');
    const accountId = rowEl?.querySelector<HTMLElement>('[data-account-id]')?.dataset?.accountId;
    if (!cell || !accountId) return;
    const row = source.getRowSnapshot(accountId);
    if (!row) return;
    const req = detailsRequest.start();
    const session = {
      target,
      message: target.dataset.accountsTooltip || '',
      lease: null as PlanDetailsLease | null,
      generation: ++generation,
    };
    activeSession = session;
    const index = [...cell.querySelectorAll('[data-accounts-tooltip]')].indexOf(target);
    void (async () => {
      try {
        session.lease = source.openPlanDetailsConsumer(accountId);
        const result = await session.lease.loadPlanDetails(accountId, session.lease.openGeneration);
        if (!req.isCurrent() || !isCurrent(session)) return;
        const merged = { ...copySnapshot(row), ...parseDetailsResult(result, accountId) };
        const fresh = buildPromotionCellModel(merged).tags[index];
        if (!fresh) return;
        session.message = fresh.tooltip;
        show(target);
      } catch {
        // 展开详情失败时保留摘要浮窗。
      }
    })();
  }

  function show(target: HTMLElement): void {
    const sameTarget = activeTarget === target;
    const message =
      sameTarget && activeSession?.target === target
        ? activeSession.message
        : target.dataset?.accountsTooltip || '';
    if (!message || !target.isConnected || !target.getClientRects().length) return;
    clearTimeout(hideTimer);
    if (!sameTarget) hide();
    if (!node) {
      node = document.createElement('div');
      node.className = 'accounts-hover-tooltip';
      node.id = 'accountsHoverTooltip';
      node.setAttribute('role', 'tooltip');
      node.addEventListener('mouseenter', () => clearTimeout(hideTimer));
      node.addEventListener('mouseleave', scheduleHide);
      node.addEventListener('focusout', scheduleHide);
      document.body.appendChild(node);
    }
    activeTarget = target;
    if (!sameTarget) previousDescription = target.getAttribute('aria-describedby');
    target.setAttribute('aria-describedby', [previousDescription, node.id].filter(Boolean).join(' '));
    node.classList.remove('is-task-step');
    node.classList.toggle('is-promotion', Boolean(target.closest('.col-trial')));
    node.tabIndex = target.closest('.col-trial') ? 0 : -1;
    node.textContent = message;
    node.hidden = false;
    node.style.left = '0px';
    node.style.top = '0px';
    node.classList.add('show');

    const rect = target.getBoundingClientRect();
    const tipRect = node.getBoundingClientRect();
    const padding = 8;
    const gap = 6;
    const left = Math.max(padding, Math.min(rect.left, window.innerWidth - tipRect.width - padding));
    let top = rect.bottom + gap;
    if (top + tipRect.height > window.innerHeight - padding && rect.top - tipRect.height - gap >= padding) {
      top = rect.top - tipRect.height - gap;
    }
    node.style.left = `${left}px`;
    node.style.top = `${Math.max(padding, Math.min(top, window.innerHeight - tipRect.height - padding))}px`;
    if (!sameTarget) loadDetails(target);
  }

  const targetFor = (el: EventTarget | null) =>
    el instanceof Element ? el.closest<HTMLElement>(TOOLTIP_SELECTOR) : null;
  const onMouseOver = (event: MouseEvent) => {
    const target = targetFor(event.target);
    if (!target || (event.relatedTarget instanceof Node && target.contains(event.relatedTarget))) return;
    show(target);
  };
  const onMouseOut = (event: MouseEvent) => {
    const target = targetFor(event.target);
    if (!target || (event.relatedTarget instanceof Node && target.contains(event.relatedTarget))) return;
    if (!activeTarget || activeTarget === target) scheduleHide();
  };
  const onFocusIn = (event: FocusEvent) => {
    const target = targetFor(event.target);
    if (target) show(target);
  };
  const onFocusOut = (event: FocusEvent) => {
    const target = targetFor(event.target);
    if (!target || (event.relatedTarget instanceof Node && target.contains(event.relatedTarget))) return;
    if (!activeTarget || activeTarget === target) scheduleHide();
  };
  const onScroll = (event: Event) => {
    if (event.target instanceof Node && node?.contains(event.target)) return;
    const target = activeTarget;
    if (target?.closest('.col-trial') && document.activeElement === target) {
      const rect = target.getBoundingClientRect();
      if (
        rect.right > 0 &&
        rect.left < window.innerWidth &&
        rect.bottom > 0 &&
        rect.top < window.innerHeight
      ) {
        show(target);
        return;
      }
    }
    hide();
  };
  const onClick = (event: MouseEvent) => {
    const target = targetFor(event.target);
    if (target?.closest('.col-trial')) {
      show(target);
      return;
    }
    if (!(event.target instanceof Node && node?.contains(event.target))) hide();
  };
  const onKeyDown = (event: KeyboardEvent) => {
    if (!activeTarget?.closest('.col-trial')) return;
    if (event.key === 'ArrowDown' && document.activeElement === activeTarget) {
      event.preventDefault();
      node?.focus({ preventScroll: true });
      return;
    }
    if (event.key !== 'Escape') return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (node?.contains(document.activeElement)) activeTarget.focus({ preventScroll: true });
    hide();
  };

  if (typeof document !== 'undefined') {
    document.addEventListener('mouseover', onMouseOver);
    document.addEventListener('mouseout', onMouseOut);
    document.addEventListener('focusin', onFocusIn);
    document.addEventListener('focus', onFocusIn, true);
    document.addEventListener('focusout', onFocusOut);
    document.addEventListener('click', onClick, true);
    document.addEventListener('keydown', onKeyDown, true);
    window.addEventListener('scroll', onScroll, true);
    window.addEventListener('resize', hide);
  }

  onScopeDispose(() => {
    hide();
    node?.remove();
    node = null;
    if (typeof document === 'undefined') return;
    document.removeEventListener('mouseover', onMouseOver);
    document.removeEventListener('mouseout', onMouseOut);
    document.removeEventListener('focusin', onFocusIn);
    document.removeEventListener('focus', onFocusIn, true);
    document.removeEventListener('focusout', onFocusOut);
    document.removeEventListener('click', onClick, true);
    document.removeEventListener('keydown', onKeyDown, true);
    window.removeEventListener('scroll', onScroll, true);
    window.removeEventListener('resize', hide);
  });

  return { sync, close, hide };
}
