function _renderPager(id, total) {
  const p = PAGERS[id];
  total = Math.max(0, Math.floor(Number(total)) || 0);
  p.total = total;
  const totalPages = Math.max(1, Math.ceil(total / p.size));
  if (p.page > totalPages) p.page = Math.max(1, totalPages);
  const start = total > 0 ? (p.page - 1) * p.size + 1 : 0;
  const end = Math.min(p.page * p.size, total);
  const sizes = id === 'accounts' ? [10, 20, 50, 100] : [20, 50, 100];
  const html = `
    <button onclick="pagerGo('${id}',-1)"${p.page <= 1 ? ' disabled' : ''}>← 上一页</button>
    <span class="pager-info">${total > 0 ? `第 ${start}–${end} 条 / 共 ${total} 条（第 ${p.page} / ${totalPages} 页）` : '无数据'}</span>
    <button onclick="pagerGo('${id}',1)"${p.page >= totalPages ? ' disabled' : ''}>下一页 →</button>
    <select onchange="pagerSetSize('${id}',this.value)">${sizes.map(s =>
      `<option value="${s}"${p.size === s ? ' selected' : ''}>${s} 条/页</option>`
    ).join('')}</select>`;
  const el = document.getElementById('pager-' + id);
  if (el) el.innerHTML = html;

  const elV2 = document.getElementById(`pager-${id}-v2`);
  if (!elV2) return;
  const range = `${total ? `${start.toLocaleString()}–${end.toLocaleString()} / ` : ''}共 ${total.toLocaleString()} 条`;
  const previous = PAGER_LAYOUTS.get(elV2);
  const samePage = previous?.page === p.page && previous.size === p.size;
  PAGER_LAYOUTS.set(elV2, {page: p.page, size: p.size, totalPages, range});
  if (samePage) {
    if (previous.range !== range) elV2.querySelector('.pager-total').textContent = range;
    if (previous.totalPages === totalPages) return;
  }
  const pages = [];
  const from = Math.max(1, Math.min(p.page - 2, totalPages - 4));
  const to = Math.min(totalPages, from + 4);
  const addPage = i => pages.push(i === p.page
    ? `<span class="pager-page" aria-current="page">${i}</span>`
    : `<button type="button" aria-label="第 ${i} 页" onclick="pagerGoTo('${id}',${i})">${i}</button>`);
  if (from > 1) addPage(1);
  if (from > 2) pages.push('<span aria-hidden="true">…</span>');
  for (let i = from; i <= to; i++) addPage(i);
  if (to < totalPages - 1) pages.push('<span aria-hidden="true">…</span>');
  if (to < totalPages) addPage(totalPages);
  const jumpDisabled = totalPages <= 1 ? ' disabled' : '';
  const jumpTitle = `输入 1 至 ${totalPages} 的整数页码`;
  const navigation = `
    <button type="button" onclick="pagerGo('${id}',-1)"${p.page <= 1 ? ' disabled' : ''} title="上一页" aria-label="上一页">‹</button>
    <span class="pager-numbers">${pages.join('')}</span><span class="pager-mobile-page">${p.page} / ${totalPages}</span>
    <button type="button" onclick="pagerGo('${id}',1)"${p.page >= totalPages ? ' disabled' : ''} title="下一页" aria-label="下一页">›</button>`;
  if (samePage) {
    // 轮询新增或移除最后一页时，保留跳页框及其正在输入的内容。
    elV2.querySelector('.pager-nav').innerHTML = navigation;
    const input = elV2.querySelector('.pager-goto input');
    input.title = jumpTitle;
    input.disabled = totalPages <= 1;
    if (input.disabled) input.value = String(p.page);
    elV2.querySelector('.pager-goto button').disabled = input.disabled;
    return;
  }
  elV2.innerHTML = `<nav class="pager-layout" aria-label="列表分页">
    <div class="pager-controls">
      <div class="pager-nav">${navigation}</div>
      <form class="pager-goto" onsubmit="pagerJump('${id}',this.elements.page.value,this.elements.page);return false">
        <label>跳至 <input type="text" name="page" inputmode="numeric" pattern="[0-9]+" required autocomplete="off" aria-label="跳转页码" title="${jumpTitle}" value="${p.page}"${jumpDisabled}> 页</label>
        <button type="submit"${jumpDisabled}>跳转</button>
      </form>
    </div>
    <div class="pager-meta">
      <span class="pager-total" aria-live="polite">${range}</span>
      <label class="pager-size">每页 <select aria-label="每页条数" onchange="pagerSetSize('${id}',this.value)">
        ${[10,20,30,50,100].map(s => `<option value="${s}"${p.size === s ? ' selected' : ''}>${s}条/页</option>`).join('')}
      </select></label>
    </div>
  </nav>`;
}

function pagerGoTo(id, page) {
  const p = PAGERS[id];
  if (!p?.total || !Number.isSafeInteger(page)) return;
  const next = Math.max(1, Math.min(page, Math.ceil(p.total / p.size)));
  if (next === p.page) return;
  p.page = next;
  _reloadPagedList(id);
}

function pagerJump(id, val, input) {
  const value = String(val).trim();
  if (!/^\d+$/.test(value) || !Number.isSafeInteger(Number(value))) return;
  pagerGoTo(id, Number(value));
  if (input) input.value = String(PAGERS[id].page);
}

function _reloadPagedList(id) {
  ({ jobs: refreshJobs, accounts: loadAccounts })[id]?.();
}

function pagerGo(id, dir) {
  pagerGoTo(id, PAGERS[id].page + dir);
}

function pagerSetSize(id, val) {
  const pager = PAGERS[id];
  if (!pager) return;
  const parsed = parseInt(val, 10);
  // 账号表默认 10 条/页；无效输入沿用当前值，避免分页重置时退回 20。
  pager.size = Number.isFinite(parsed) && parsed > 0
    ? parsed
    : (pager.size || (id === 'accounts' ? 10 : 20));
  pager.page = 1;
  _reloadPagedList(id);
}
