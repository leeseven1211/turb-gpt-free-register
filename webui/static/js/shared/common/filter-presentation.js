function columnFilterIcon(type) {
  if (type === 'search') {
    return `<svg class="column-filter-trigger-icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="3.75"></circle><path d="m10 10 3 3"></path></svg>`;
  }
  if (type === 'date' || type === 'date-range') {
    return `<svg class="column-filter-trigger-icon" viewBox="0 0 16 16" aria-hidden="true"><rect x="2.5" y="3.5" width="11" height="10" rx="2"></rect><path d="M5 2v3M11 2v3M2.5 6.5h11"></path></svg>`;
  }
  return `<svg class="column-filter-trigger-icon" viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 3.5h11L9.3 8.3v3.4l-2.6 1.2V8.3z"></path></svg>`;
}

function columnFilterControls(header) {
  if (!header) return [];
  return Array.from(header.querySelectorAll('.column-filter-search input, .column-filter-native, .column-filter-date-field input'));
}

function columnFilterEmptyValue(header, control) {
  return control?.id === header?.dataset.columnFilter ? (header.dataset.filterEmptyValue || '') : '';
}

function refreshColumnFilterState(control) {
  const header = control?.closest?.('[data-column-filter]');
  if (!header) return;
  const hasValue = columnFilterControls(header).some(item => columnFilterValue(item) !== columnFilterEmptyValue(header, item));
  header.classList.toggle('has-filter-value', hasValue);
  if (control.matches?.('select')) renderColumnFilterOptions(control);
  renderColumnFilterSummaryForTable(header.closest('table[data-resizable-table]'));
}

function refreshColumnFilterStates() {
  document.querySelectorAll('[data-column-filter]').forEach(header => {
    const control = document.getElementById(header.dataset.columnFilter);
    if (control) refreshColumnFilterState(control);
  });
  document.querySelectorAll('table[data-resizable-table]').forEach(renderColumnFilterSummaryForTable);
}

function closeColumnFilterPopovers(exceptHeader = null) {
  document.querySelectorAll('.column-filter-header.is-filter-open').forEach(header => {
    if (header === exceptHeader) return;
    header.classList.remove('is-filter-open');
    header.querySelector('[data-column-filter-trigger]')?.setAttribute('aria-expanded', 'false');
  });
}

function closeColumnFilterSearches(exceptHeader = null, restoreFocus = false) {
  document.querySelectorAll('.column-filter-header.is-searching').forEach(header => {
    if (header === exceptHeader) return;
    header.classList.remove('is-searching');
    if (restoreFocus) header.querySelector('[data-column-filter-trigger]')?.focus({preventScroll:true});
  });
}

function positionColumnFilterPopover(header) {
  const trigger = header?.querySelector('[data-column-filter-trigger]');
  const popover = header?.querySelector('.column-filter-popover');
  if (!trigger || !popover) return;
  const rect = trigger.getBoundingClientRect();
  const type = header.dataset.filterType || 'search';
  const preferredWidth = type === 'select'
    ? columnFilterOptionWidth(header)
    : type === 'date-range'
    ? 292
    : type === 'date'
      ? 202
      : Math.min(220, Math.max(148, rect.width + 42));
  const width = Math.min(preferredWidth, Math.max(148, window.innerWidth - 20));
  const left = Math.max(10, Math.min(rect.left, window.innerWidth - width - 10));
  popover.style.width = `${width}px`;
  const estimatedHeight = Math.max(48, popover.offsetHeight || 48);
  const below = rect.bottom + 6;
  const top = below + estimatedHeight <= window.innerHeight - 10
    ? below
    : Math.max(10, rect.top - estimatedHeight - 6);
  popover.style.left = `${left}px`;
  popover.style.top = `${top}px`;
}

function columnFilterOptionWidth(header) {
  const labels = Array.from(header?.querySelectorAll('.column-filter-option span:first-child') || [])
    .map(item => item.textContent || '');
  const widest = Math.max(...labels.map(columnTextWidth), 0);
  return Math.min(360, Math.max(148, widest + 54));
}

function renderColumnFilterOptions(select) {
  const header = select?.closest?.('.column-filter-header');
  const list = header?.querySelector('[data-column-filter-options]');
  if (!header || !list) return;
  const statusFilter = select.dataset.facetGroup === 'status';
  const focusedValue = list.contains(document.activeElement)
    ? document.activeElement?.closest('[data-column-filter-option]')?.dataset.columnFilterOption
    : null;
  const scrollTop = list.scrollTop;
  list.innerHTML = Array.from(select.options).map(option => `
    <button type="button" class="column-filter-option" role="${select.multiple ? 'menuitemcheckbox' : 'menuitemradio'}"
      data-column-filter-option="${attrEsc(option.value)}"${statusFilter && option.value ? ` data-filter-status="${attrEsc(option.value)}"` : ''} aria-checked="${option.selected ? 'true' : 'false'}">
      <span>${esc(option.textContent || option.label || '全部')}</span>
      <svg class="column-filter-option-check" viewBox="0 0 16 16" aria-hidden="true">${select.multiple ? '<rect x="1" y="1" width="14" height="14" rx="3"></rect>' : ''}<path d="m3 8.3 3.1 3L13 4.7"></path></svg>
    </button>`).join('');
  list.scrollTop = scrollTop;
  if (focusedValue != null) {
    const buttons = Array.from(list.querySelectorAll('[data-column-filter-option]'));
    (buttons.find(button => button.dataset.columnFilterOption === focusedValue) || buttons[0])?.focus({preventScroll:true});
  }
}

function columnFilterDisplayValue(header) {
  const type = header.dataset.filterType || 'search';
  const primary = document.getElementById(header.dataset.columnFilter);
  if (!primary) return '';
  if (type === 'select') {
    const selected = primary.multiple ? Array.from(primary.selectedOptions).filter(option => option.value) : [primary.options?.[primary.selectedIndex]].filter(Boolean);
    return selected.map(option => String(option.textContent || '').replace(/\s*·\s*\d+\s*$/, '')).join('、');
  }
  if (type === 'date-range') {
    const end = document.getElementById(header.dataset.filterEndId || '');
    return [primary.value, end?.value].filter(Boolean).join(' → ');
  }
  return String(primary.value || '').trim();
}

function renderColumnFilterSummaryForTable(table) {
  if (!table) return;
  const scope = table.dataset.resizableTable;
  const summary = document.querySelector(`[data-filter-summary="${scope}"]`);
  if (!summary) return;
  const active = Array.from(table.querySelectorAll('[data-column-filter].has-filter-value')).map(header => ({
    id: header.dataset.columnFilter,
    label: header.dataset.filterTitle || '',
    value: columnFilterDisplayValue(header),
  })).filter(item => item.value);
  // A search input emits change on blur. Keep the chip receiving that click in the DOM.
  const state = JSON.stringify(active);
  if (summary.dataset.filterState === state) return;
  summary.dataset.filterState = state;
  summary.hidden = active.length === 0;
  if (!active.length) {
    summary.innerHTML = '';
    return;
  }
  summary.innerHTML = `
    <span class="column-filter-summary-label">当前筛选</span>
    ${active.map(item => `<button type="button" class="column-filter-chip" data-clear-filter-id="${attrEsc(item.id)}" title="清除 ${attrEsc(item.label)} 筛选"><span>${esc(item.label)}：${esc(item.value)}</span><span class="column-filter-chip-close" aria-hidden="true">×</span></button>`).join('')}
    <button type="button" class="column-filter-summary-clear" data-clear-all-column-filters="${attrEsc(scope)}">清除全部</button>`;
}

function clearColumnFilterHeader(header, {focus=false, close=false} = {}) {
  if (!header) return;
  const controls = columnFilterControls(header);
  const primary = document.getElementById(header.dataset.columnFilter);
  controls.forEach(control => setColumnFilterValue(control, columnFilterEmptyValue(header, control)));
  if (primary) {
    refreshColumnFilterState(primary);
    const eventName = primary.matches('input[type="search"]') ? 'input' : 'change';
    primary.dispatchEvent(new Event(eventName, {bubbles:true}));
  }
  if (close) {
    closeColumnFilterPopovers();
    closeColumnFilterSearches();
  }
  if (focus) primary?.focus({preventScroll:true});
}
