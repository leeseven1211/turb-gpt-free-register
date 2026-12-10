function applyResizableTableWidths(table, widths) {
  const cols = Array.from(table.querySelectorAll('colgroup col'));
  if (!cols.length || !Array.isArray(widths) || widths.length !== cols.length) return;
  const total = widths.reduce((sum, value) => sum + Math.max(0, Number(value) || 0), 0) || 100;
  cols.forEach((col, index) => { col.style.width = `${Math.max(0, Number(widths[index]) || 0) / total * 100}%`; });
}

function readSavedTableWidths(key, expectedLength) {
  try {
    const widths = JSON.parse(localStorage.getItem(TABLE_WIDTH_STORAGE_PREFIX + key) || 'null');
    return Array.isArray(widths) && widths.length === expectedLength ? widths : null;
  } catch(e) { return null; }
}

function readSavedTableTotal(key) {
  const total = Number(localStorage.getItem(TABLE_WIDTH_TOTAL_STORAGE_PREFIX + key) || 0);
  return Number.isFinite(total) && total > 0 ? total : 0;
}

function isCompactTableLayout() {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false;
  return window.matchMedia('(max-width: 860px)').matches;
}

// 手机端列表中已改为卡片流，固定像素宽度会把卡片撑出屏幕，直接不写内联宽度。
function applyTablePixelWidth(table, width) {
  if (!table) return;
  if (isCompactTableLayout()) {
    // 手机端是卡片流，任何像素宽度都会把列表撑出屏幕。
    table.style.setProperty('width', '100%', 'important');
    return;
  }
  table.style.setProperty('width', `${width}px`, 'important');
}

function saveTableWidths(key, widths, total = 0) {
  const precision = key === 'accounts' ? 8 : 4;
  localStorage.setItem(TABLE_WIDTH_STORAGE_PREFIX + key, JSON.stringify(widths.map(value => Number(value.toFixed(precision)))));
  if (total > 0) localStorage.setItem(TABLE_WIDTH_TOTAL_STORAGE_PREFIX + key, String(key === 'accounts' ? Number(total.toFixed(4)) : Math.round(total)));
  if (key === 'accounts') localStorage.setItem(ACCOUNT_COLUMN_LAYOUT_STORAGE_KEY, ACCOUNT_COLUMN_LAYOUT_VERSION);
}

function resetResizableTable(key) {
  const table = document.querySelector(`table[data-resizable-table="${key}"]`);
  if (!table) return;
  localStorage.removeItem(TABLE_WIDTH_STORAGE_PREFIX + key);
  localStorage.removeItem(TABLE_WIDTH_TOTAL_STORAGE_PREFIX + key);
  if (key === 'accounts') localStorage.removeItem(ACCOUNT_COLUMN_LAYOUT_STORAGE_KEY);
  table.dataset.autoSized = '0';
  table.style.removeProperty('width');
  if (key === 'accounts') applyTablePixelWidth(table, 1500);
  applyResizableTableWidths(table, TABLE_DEFAULT_WIDTHS[key]);
  showToast('已恢复默认列宽');
}

function columnTextWidth(value) {
  return Array.from(String(value || '')).reduce(
    (total, char) => total + (/^[\x00-\x7f]$/.test(char) ? 7 : 12),
    0,
  );
}

function migrateAccountTableWidths(expectedLength = 16) {
  const key = 'accounts';
  const savedWidths = readSavedTableWidths(key, expectedLength)
    || (expectedLength === 16 ? readSavedTableWidths(key, 15) : null);
  let effectiveWidths = savedWidths || TABLE_DEFAULT_WIDTHS.accounts;
  const needsDriverColumn = savedWidths?.length === 15 && expectedLength === 16;
  let tableWidth = readSavedTableTotal(key) || (needsDriverColumn ? 1396 : 1500);
  const layoutVersion = localStorage.getItem(ACCOUNT_COLUMN_LAYOUT_STORAGE_KEY);
  if (savedWidths && layoutVersion !== ACCOUNT_COLUMN_LAYOUT_VERSION) {
    const weights = savedWidths.map(value => Math.max(0, Number(value) || 0));
    const weightTotal = weights.reduce((sum, value) => sum + value, 0);
    const lastIndex = weights.length - 1;
    const actionWidth = weightTotal > 0 ? weights[lastIndex] / weightTotal * tableWidth : 0;
    const defaultActionWidth = TABLE_DEFAULT_WIDTHS.accounts.at(-1);
    // 旧相邻拖动布局会把创建列收窄的空间转给操作列；升级时清理一次，
    // 保留前面各列的像素宽度。新版本中主动拖宽的末列继续正常记忆。
    const hasTransferredSpace = layoutVersion === '1' && actionWidth > defaultActionWidth;
    const hasLegacyBlank = actionWidth > defaultActionWidth * 2 && actionWidth > tableWidth * .2;
    if (hasTransferredSpace || hasLegacyBlank) {
      effectiveWidths = weights.map(value => value / weightTotal * tableWidth);
      effectiveWidths[lastIndex] = defaultActionWidth;
      tableWidth = Number(effectiveWidths.reduce((sum, value) => sum + value, 0).toFixed(4));
      saveTableWidths(key, effectiveWidths.map(value => value / tableWidth), tableWidth);
    }
    localStorage.setItem(ACCOUNT_COLUMN_LAYOUT_STORAGE_KEY, ACCOUNT_COLUMN_LAYOUT_VERSION);
  }
  if (needsDriverColumn) {
    // 先还原历史列的像素宽度，再插入注册驱动列，避免后续列错位或被压缩。
    const weightTotal = effectiveWidths.reduce((sum, value) => sum + Math.max(0, Number(value) || 0), 0);
    effectiveWidths = effectiveWidths.map(value => weightTotal > 0 ? Math.max(0, Number(value) || 0) / weightTotal * tableWidth : 0);
    effectiveWidths.splice(4, 0, TABLE_DEFAULT_WIDTHS.accounts[4]);
    tableWidth = Number(effectiveWidths.reduce((sum, value) => sum + value, 0).toFixed(4));
    saveTableWidths(key, effectiveWidths.map(value => value / tableWidth), tableWidth);
  }
  return {widths: effectiveWidths, total: tableWidth};
}

function initResizableTable(table) {
  if (!table || table.dataset.resizableReady === '1') return;
  const key = table.dataset.resizableTable;
  const cols = Array.from(table.querySelectorAll('colgroup col'));
  const headers = Array.from(table.querySelectorAll('thead tr:first-child th'));
  if (!key || !cols.length || cols.length !== headers.length) return;
  table.dataset.resizableReady = '1';
  let effectiveWidths = readSavedTableWidths(key, cols.length) || TABLE_DEFAULT_WIDTHS[key];
  if (key === 'accounts') {
    const layout = migrateAccountTableWidths(cols.length);
    effectiveWidths = layout.widths;
    applyTablePixelWidth(table, layout.total);
  }
  applyResizableTableWidths(table, effectiveWidths);

  headers.forEach((header, index) => {
    // 账号表最后一列也需要可调宽；其他表继续沿用末列无拖动手柄的旧行为。
    if (header.classList.contains('col-check') || (key !== 'accounts' && index >= headers.length - 1)) return;
    const handle = document.createElement('span');
    handle.className = 'table-col-resizer';
    const columnTitle = header.dataset?.filterTitle || String(header.firstChild?.textContent || header.textContent || '').trim();
    handle.title = key === 'accounts' && columnTitle ? `拖动右边界调整「${columnTitle}」列宽` : '拖动调整列宽';
    handle.setAttribute('aria-hidden', 'true');
    header.appendChild(handle);
    handle.addEventListener('pointerdown', event => {
      if (event.button !== 0) return;
      event.preventDefault();
      event.stopPropagation();
      const tableWidth = Math.max(1, table.getBoundingClientRect().width);
      const startX = event.clientX;
      const startWidths = headers.map(item => item.getBoundingClientRect().width);
      const nextIndex = index + 1;
      const minCurrent = key === 'accounts'
        ? ACCOUNT_COLUMN_MIN_WIDTH
        : (header.classList.contains('col-id') || header.classList.contains('task-col-id')) ? 72 : 64;
      const minNext = key === 'accounts'
        ? 0
        : (headers[nextIndex].classList.contains('col-actions') || headers[nextIndex].classList.contains('task-col-actions')) ? 108 : 64;
      handle.classList.add('is-dragging');
      document.body.classList.add('is-resizing-table-column');

      const onMove = moveEvent => {
        let delta = moveEvent.clientX - startX;
        if (key === 'accounts') {
          // 账号列独立调整，整表跟随当前列增减，不把宽度转移给相邻列。
          delta = Math.max(minCurrent - startWidths[index], delta);
          const nextWidths = [...startWidths];
          nextWidths[index] += delta;
          const nextTableWidth = Math.max(1, tableWidth + delta);
          applyTablePixelWidth(table, nextTableWidth);
          applyResizableTableWidths(table, nextWidths.map(value => value / nextTableWidth));
          return;
        }
        delta = Math.max(minCurrent - startWidths[index], Math.min(delta, startWidths[nextIndex] - minNext));
        const nextWidths = [...startWidths];
        nextWidths[index] += delta;
        nextWidths[nextIndex] -= delta;
        applyResizableTableWidths(table, nextWidths.map(value => value / tableWidth));
      };
      const onUp = () => {
        document.removeEventListener('pointermove', onMove);
        document.removeEventListener('pointerup', onUp);
        document.removeEventListener('pointercancel', onUp);
        handle.classList.remove('is-dragging');
        document.body.classList.remove('is-resizing-table-column');
        const finalWidth = Math.max(1, table.getBoundingClientRect().width);
        saveTableWidths(key, headers.map(item => item.getBoundingClientRect().width / finalWidth), finalWidth);
        table.dataset.autoSized = '1';
      };
      document.addEventListener('pointermove', onMove);
      document.addEventListener('pointerup', onUp);
      document.addEventListener('pointercancel', onUp);
    });
  });
}

function initResizableTables() {
  document.querySelectorAll('table[data-resizable-table]').forEach(initResizableTable);
  const resetButtons = {
    btnResetJobsColumnsV2: 'jobs',
    btnResetAccountsColumnsV2: 'accounts',
  };
  Object.entries(resetButtons).forEach(([id, key]) => {
    document.getElementById(id)?.addEventListener('click', () => resetResizableTable(key));
  });
  const syncCompactTableWidths = () => {
    document.querySelectorAll('table[data-resizable-table]').forEach(table => {
      const key = table.dataset.resizableTable;
      if (isCompactTableLayout()) {
        table.style.setProperty('width', '100%', 'important');
        return;
      }
      const current = table.style.getPropertyValue('width');
      if (current && current !== '100%') return;
      const total = readSavedTableTotal(key) || (key === 'accounts' ? 1500 : 0);
      if (total) applyTablePixelWidth(table, total);
    });
  };
  syncCompactTableWidths();
  window.addEventListener('resize', debounce(syncCompactTableWidths, 150));
}
