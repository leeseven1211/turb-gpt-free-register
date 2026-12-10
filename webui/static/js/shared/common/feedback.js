function inferToastTone(text) {
  const s = String(text || '').trim();
  if (!s) return 'info';
  if (/失败|错误|出错|无效|异常|不可用|超时|拒绝|不能为空|未能|无法|找不到|未找到|未就绪|缺少|不允许|不能|非法|超限|中断|崩溃/.test(s)) {
    return 'error';
  }
  if (/请先|注意|需重启|重启后生效|警告|部分|跳过|尚未|不足|上限|冲突|重复|为空|没有可|没有匹配|暂无|仍在执行|待处理/.test(s)) {
    return 'warning';
  }
  if (/成功|已保存|已复制|已启动|已开始|已恢复|已创建|已删除|已提交|已入队|已同步|已通过|已更新|已更换|已接受|已受理|已完成|已归档|已清空|已重置|已解绑|已绑定|已取消|已终止|已暂停|已停止|已发送|已导出|已上传|已释放|已加入|已移除|已标记|已刷新|已触发|已撤销|已应用|已写入|连接正常|测试通过|通过/.test(s)) {
    return 'success';
  }
  return 'info';
}

function normalizeToastInput(input, options) {
  let payload = {};
  if (input && typeof input === 'object' && !Array.isArray(input)) {
    payload = { ...input };
  } else {
    payload = { message: input == null ? '' : String(input) };
    if (typeof options === 'string') payload.tone = options;
    else if (options && typeof options === 'object') payload = { ...payload, ...options };
  }
  const message = String(payload.message ?? '').trim();
  const title = String(payload.title ?? '').trim();
  const details = String(payload.details ?? '').trim();
  const rawTone = String(payload.tone ?? '').trim().toLowerCase();
  const tone = ['success', 'error', 'warning', 'info'].includes(rawTone)
    ? rawTone
    : inferToastTone(`${title} ${message} ${details}`);
  const duration = Number.isFinite(Number(payload.duration)) && Number(payload.duration) >= 0
    ? Number(payload.duration)
    : TOAST_DEFAULT_DURATION[tone];
  return { message, title, details, tone, duration };
}

function syncToastPopover(container, open) {
  if (!container) return;
  if (open) {
    container.classList.add('show');
    if (typeof container.showPopover === 'function') {
      try {
        const isOpen = typeof container.matches === 'function' && container.matches(':popover-open');
        const hasOpenDialog = Boolean(document.querySelector('dialog[open]'));
        if (isOpen && hasOpenDialog) container.hidePopover();
        if (!isOpen || hasOpenDialog) container.showPopover();
      } catch (_) {}
    }
    return;
  }
  container.classList.remove('show');
  if (typeof container.hidePopover === 'function') {
    try {
      if (typeof container.matches !== 'function' || container.matches(':popover-open')) {
        container.hidePopover();
      }
    } catch (_) {}
  }
}

function showToast(t, options) {
  const container = $('#toast');
  if (!container) return null;
  const spec = normalizeToastInput(t, options);
  if (!spec.message && !spec.title) return null;

  const dedupeKey = `${spec.tone}|${spec.title}|${spec.message}|${spec.details}`;
  const activeItems = Array.from(container.children).filter(node => !node.classList.contains('is-leaving'));
  const duplicate = activeItems.find(node => node.dataset.toastKey === dedupeKey);
  if (duplicate && typeof duplicate._refreshToast === 'function') {
    if (container.firstElementChild !== duplicate) container.prepend(duplicate);
    syncToastPopover(container, true);
    duplicate._refreshToast(spec.duration);
    return duplicate._dismissToast;
  }

  while (activeItems.length >= TOAST_MAX_VISIBLE) {
    const oldest = activeItems.pop();
    if (oldest && typeof oldest._dismissToast === 'function') oldest._dismissToast(true);
    else oldest?.remove();
  }

  const item = document.createElement('div');
  item.className = `toast-item is-${spec.tone}`;
  item.dataset.toastKey = dedupeKey;
  item.dataset.toastTone = spec.tone;
  item.setAttribute('role', spec.tone === 'error' ? 'alert' : 'status');

  const icon = document.createElement('span');
  icon.className = 'toast-icon';
  icon.setAttribute('aria-hidden', 'true');
  icon.innerHTML = TOAST_ICONS[spec.tone] || TOAST_ICONS.info;

  const body = document.createElement('div');
  body.className = 'toast-body';
  if (spec.title) {
    const titleEl = document.createElement('div');
    titleEl.className = 'toast-title';
    titleEl.textContent = spec.title;
    body.appendChild(titleEl);
  }
  if (spec.message) {
    const msgEl = document.createElement('div');
    msgEl.className = 'toast-message';
    msgEl.textContent = spec.message;
    body.appendChild(msgEl);
  }
  if (spec.details) {
    const detailsEl = document.createElement('div');
    detailsEl.className = 'toast-details';
    detailsEl.textContent = spec.details;
    body.appendChild(detailsEl);
  }

  const closeBtn = document.createElement('button');
  closeBtn.type = 'button';
  closeBtn.className = 'toast-close';
  closeBtn.setAttribute('aria-label', '关闭通知');
  closeBtn.textContent = '×';

  item.append(icon, body, closeBtn);

  let progressEl = null;
  if (spec.duration > 0) {
    progressEl = document.createElement('span');
    progressEl.className = 'toast-progress';
    progressEl.setAttribute('aria-hidden', 'true');
    progressEl.style.setProperty('--toast-duration', `${spec.duration}ms`);
    item.appendChild(progressEl);
  }

  let timerId = null;
  let remaining = spec.duration;
  let deadline = 0;
  let paused = false;
  let dismissed = false;

  const finalizeRemove = () => {
    item.remove();
    if (!container.childElementCount) syncToastPopover(container, false);
  };

  const dismiss = (immediate = false) => {
    if (dismissed) return;
    dismissed = true;
    clearTimeout(timerId);
    if (immediate) {
      finalizeRemove();
      return;
    }
    item.classList.remove('is-visible');
    item.classList.add('is-leaving');
    setTimeout(finalizeRemove, 200);
  };

  const scheduleDismiss = delay => {
    clearTimeout(timerId);
    if (!(delay > 0) || dismissed) return;
    remaining = delay;
    deadline = Date.now() + delay;
    timerId = setTimeout(() => dismiss(false), delay);
  };

  const pause = () => {
    if (paused || dismissed || !(remaining > 0)) return;
    paused = true;
    clearTimeout(timerId);
    remaining = Math.max(1200, deadline - Date.now());
  };

  const resume = () => {
    if (!paused || dismissed) return;
    paused = false;
    if (remaining > 0) scheduleDismiss(remaining);
  };

  item._dismissToast = dismiss;
  item._refreshToast = nextDuration => {
    if (dismissed) return;
    const ms = nextDuration > 0 ? nextDuration : spec.duration;
    if (progressEl && ms > 0) {
      progressEl.style.animation = 'none';
      void progressEl.offsetWidth;
      progressEl.style.setProperty('--toast-duration', `${ms}ms`);
      progressEl.style.animation = '';
    }
    item.classList.remove('is-pulsing');
    void item.offsetWidth;
    item.classList.add('is-pulsing');
    paused = false;
    if (ms > 0) scheduleDismiss(ms);
  };

  closeBtn.addEventListener('click', () => dismiss(false));
  item.addEventListener('mouseenter', pause);
  item.addEventListener('mouseleave', resume);
  item.addEventListener('focusin', pause);
  item.addEventListener('focusout', resume);

  container.prepend(item);
  syncToastPopover(container, true);
  requestAnimationFrame(() => {
    if (!dismissed) item.classList.add('is-visible');
  });
  if (spec.duration > 0) scheduleDismiss(spec.duration);
  return dismiss;
}

async function copyText(text, showFeedback = true) {
  if (!text) return false;
  try {
    if (navigator.clipboard && window.isSecureContext) await navigator.clipboard.writeText(text);
    else {
      const previousFocus = document.activeElement;
      const textarea = document.createElement('textarea');
      textarea.value = text;
      textarea.style.position = 'fixed';
      textarea.style.opacity = '0';
      const container = previousFocus?.closest('dialog[open], [role="dialog"]') || document.body;
      container.appendChild(textarea);
      try {
        textarea.select();
        if (!document.execCommand('copy')) throw new Error('复制失败');
      } finally {
        textarea.remove();
        if (previousFocus instanceof HTMLElement && previousFocus.isConnected) previousFocus.focus({preventScroll: true});
      }
    }
    if (showFeedback) showToast('已复制');
    return true;
  } catch(e) {
    if (showFeedback) showToast('复制失败');
    return false;
  }
}
