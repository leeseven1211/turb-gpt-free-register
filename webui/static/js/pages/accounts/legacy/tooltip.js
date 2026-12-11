function rememberTaskTooltipView() {
  return {
    hovered: Boolean(_accountsTooltipNode?.matches(':hover')),
    focused: Boolean(_accountsTooltipNode?.contains(document.activeElement)),
    scrollTop: _accountsTooltipNode?.scrollTop || 0,
  };
}

function restoreTaskTooltipView(target, view) {
  if (!target.matches(':hover') && target !== document.activeElement && !view?.hovered && !view?.focused) return;
  _showAccountsTooltip(target);
  _accountsTooltipNode.scrollTop = view?.scrollTop || 0;
  if (view?.focused) _accountsTooltipNode.focus({preventScroll:true});
}

function _accountsTooltipSelector() {
  return '.accounts-table-v2 .col-plan [data-accounts-tooltip], .accounts-table-v2 .col-quota [data-accounts-tooltip], .accounts-table-v2 .col-trial [data-accounts-tooltip], #accountTaskStageProgress [data-accounts-tooltip], #batchProgressListV2 [data-accounts-tooltip], #accountTasksBody [data-account-task-result-tooltip]';
}

function _hideAccountsTooltip() {
  clearTimeout(_accountsTooltipHideTimer);
  const session = _accountsTooltipSession;
  _accountsTooltipSession = null;
  ++_accountsTooltipOpenGeneration;
  session?.lease?.release();
  if (_accountsTooltipNode) { _accountsTooltipNode.classList.remove('show'); _accountsTooltipNode.hidden = true; }
  if (_accountsTooltipTarget) {
    if (_accountsTooltipDescription == null) _accountsTooltipTarget.removeAttribute('aria-describedby');
    else _accountsTooltipTarget.setAttribute('aria-describedby', _accountsTooltipDescription);
  }
  _accountsTooltipTarget = null;
  _accountsTooltipDescription = null;
}

function closeAccountsVueTooltip() {
  const target = _accountsTooltipTarget;
  const focused = _accountsTooltipNode?.contains(document.activeElement);
  _hideAccountsTooltip();
  if (focused && target?.isConnected) target.focus?.({preventScroll:true});
}

function syncAccountsVueTooltip() {
  // A Vue v-html replacement need not emit mouseleave for its old target.
  if (_accountsTooltipTarget && !_accountsTooltipTarget.isConnected) _hideAccountsTooltip();
}

function _accountsTooltipIsCurrent(session) {
  syncAccountsVueTooltip();
  return Boolean(session && _accountsTooltipSession === session && session.openGeneration === _accountsTooltipOpenGeneration
    && _accountsTooltipTarget === session.target && session.target.isConnected);
}

function _loadAccountsTooltipDetails(target) {
  const cell = target.closest('.col-trial');
  if (!cell) return;
  const accountId = target.closest('tr')?.querySelector?.('[data-account-id]')?.dataset?.accountId;
  if (!accountId) return;
  const facade = window.AccountsPage;
  const owner = facade?.isReady?.() ? facade : null;
  if (!owner) return;
  const row = owner.getRowSnapshot(String(accountId));
  if (!row) return;
  const session = {target, id: String(accountId), account: _copyAccountConsumerSnapshot(row),
    lease: null, message: target.dataset.accountsTooltip, openGeneration: ++_accountsTooltipOpenGeneration};
  _accountsTooltipSession = session;
  const index = [...cell.querySelectorAll('[data-accounts-tooltip]')].indexOf(target);
  void (async () => {
    try {
      session.lease = owner.openPlanDetailsConsumer(session.id);
      const result = await session.lease.loadPlanDetails(session.id, session.lease.openGeneration);
      if (!_accountsTooltipIsCurrent(session)) return;
      Object.assign(session.account, _accountConsumerDetails(result, session.id));
      if (!_accountsTooltipIsCurrent(session)) return;
      const holder = document.createElement('div');
      holder.innerHTML = _promotionCell(session.account);
      const fresh = holder.querySelectorAll('[data-accounts-tooltip]')[index];
      if (!fresh) return;
      session.message = fresh.dataset.accountsTooltip;
      // Keep the Vue-owned row and its DOM dataset unchanged.
      _showAccountsTooltip(target);
    } catch (_) {
      // The summary remains useful when the optional expanded detail fails.
    }
  })();
}

function _scheduleAccountsTooltipHide() {
  clearTimeout(_accountsTooltipHideTimer);
  _accountsTooltipHideTimer = setTimeout(() => {
    if (_accountsTooltipNode?.matches(':hover') || _accountsTooltipNode?.contains(document.activeElement)) return;
    _hideAccountsTooltip();
  }, 150);
}

function _showAccountsTooltip(target) {
  const sameTarget = _accountsTooltipTarget === target;
  const message = sameTarget && _accountsTooltipSession?.target === target
    ? _accountsTooltipSession.message : target?.dataset?.accountsTooltip || '';
  if (!message || !target.isConnected || !target.getClientRects().length) return;
  clearTimeout(_accountsTooltipHideTimer);
  if (!sameTarget) _hideAccountsTooltip();
  if (!_accountsTooltipNode) {
    _accountsTooltipNode = document.createElement('div');
    _accountsTooltipNode.className = 'accounts-hover-tooltip';
    _accountsTooltipNode.id = 'accountsHoverTooltip';
    _accountsTooltipNode.setAttribute('role', 'tooltip');
    _accountsTooltipNode.addEventListener('mouseenter', () => clearTimeout(_accountsTooltipHideTimer));
    _accountsTooltipNode.addEventListener('mouseleave', _scheduleAccountsTooltipHide);
    _accountsTooltipNode.addEventListener('focusout', _scheduleAccountsTooltipHide);
    document.body.appendChild(_accountsTooltipNode);
  }

  _accountsTooltipTarget = target;
  if (!sameTarget) _accountsTooltipDescription = target.getAttribute('aria-describedby');
  target.setAttribute('aria-describedby', [_accountsTooltipDescription, _accountsTooltipNode.id].filter(Boolean).join(' '));
  _accountsTooltipNode.classList.toggle('is-task-step', Boolean(target.closest('#accountTaskStageProgress, #batchProgressListV2, [data-account-task-result-tooltip]')));
  _accountsTooltipNode.classList.toggle('is-promotion', Boolean(target.closest('.col-trial')));
  _accountsTooltipNode.tabIndex = target.closest('#accountTaskStageProgress, #batchProgressListV2, .col-trial, [data-account-task-result-tooltip]') ? 0 : -1;
  _accountsTooltipNode.textContent = message;
  _accountsTooltipNode.hidden = false;
  _accountsTooltipNode.style.left = '0px';
  _accountsTooltipNode.style.top = '0px';
  _accountsTooltipNode.classList.add('show');

  const rect = target.getBoundingClientRect();
  const tipRect = _accountsTooltipNode.getBoundingClientRect();
  const padding = 8;
  const gap = 6;
  const left = Math.max(padding, Math.min(rect.left, window.innerWidth - tipRect.width - padding));
  let top = rect.bottom + gap;
  if (top + tipRect.height > window.innerHeight - padding && rect.top - tipRect.height - gap >= padding) {
    top = rect.top - tipRect.height - gap;
  }
  _accountsTooltipNode.style.left = `${left}px`;
  _accountsTooltipNode.style.top = `${Math.max(padding, Math.min(top, window.innerHeight - tipRect.height - padding))}px`;
  if (!sameTarget) _loadAccountsTooltipDetails(target);
}

function bindAccountsHoverTooltips() {
  if (_accountsTooltipBound) return;
  _accountsTooltipBound = true;
  const targetFor = (node) => node?.closest?.(_accountsTooltipSelector()) || null;
  const showFocusedTooltip = (event) => {
    const target = targetFor(event.target);
    if (target && (!target.closest('#accountTaskStageProgress, #batchProgressListV2') || target.matches(':focus-visible'))) _showAccountsTooltip(target);
  };
  document.addEventListener('mouseover', (event) => {
    const target = targetFor(event.target);
    if (!target || (event.relatedTarget && target.contains(event.relatedTarget))) return;
    if (target.closest('#accountTaskStageProgress, #batchProgressListV2') && !window.matchMedia('(hover: hover)').matches) return;
    _showAccountsTooltip(target);
  });
  document.addEventListener('mouseout', (event) => {
    const target = targetFor(event.target);
    if (!target || (event.relatedTarget && target.contains(event.relatedTarget))) return;
    if (!_accountsTooltipTarget || _accountsTooltipTarget === target) _scheduleAccountsTooltipHide();
  });
  document.addEventListener('focusin', showFocusedTooltip);
  // 捕获 focus 与 focusin 共用入口，键盘聚焦也能打开完整优惠提示。
  document.addEventListener('focus', showFocusedTooltip, true);
  document.addEventListener('focusout', (event) => {
    const target = targetFor(event.target);
    if (!target || (event.relatedTarget && target.contains(event.relatedTarget))) return;
    if (!_accountsTooltipTarget || _accountsTooltipTarget === target) _scheduleAccountsTooltipHide();
  });
  window.addEventListener('scroll', event => {
    if (_accountsTooltipNode?.contains(event.target)) return;
    const target = _accountsTooltipTarget;
    // 聚焦可触发表格自动横向滚动，仍可见的优惠或任务结果需要重新定位提示。
    if ((target?.closest('.col-trial') || target?.closest('[data-account-task-result-tooltip]')) && document.activeElement === target) {
      const rect = target.getBoundingClientRect();
      if (rect.right > 0 && rect.left < window.innerWidth && rect.bottom > 0 && rect.top < window.innerHeight) {
        _showAccountsTooltip(target);
        return;
      }
    }
    _hideAccountsTooltip();
  }, true);
  window.addEventListener('resize', _hideAccountsTooltip);
  document.addEventListener('click', event => {
    const target = targetFor(event.target);
    if (target?.closest('.col-trial, [data-account-task-result-tooltip]')) {
      _showAccountsTooltip(target);
      return;
    }
    if (!_accountsTooltipNode?.contains(event.target)) _hideAccountsTooltip();
  }, true);
  document.addEventListener('keydown', event => {
    if (!_accountsTooltipTarget?.closest('#accountTaskStageProgress, #batchProgressListV2, .col-trial, [data-account-task-result-tooltip]')) return;
    if (event.key === 'ArrowDown' && document.activeElement === _accountsTooltipTarget) {
      event.preventDefault();
      _accountsTooltipNode?.focus({preventScroll:true});
      return;
    }
    if (event.key !== 'Escape') return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (_accountsTooltipNode?.contains(document.activeElement)) _accountsTooltipTarget.focus({preventScroll:true});
    _hideAccountsTooltip();
  }, true);
}
