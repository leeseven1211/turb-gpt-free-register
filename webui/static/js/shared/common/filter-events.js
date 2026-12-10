function initColumnFilters() {
  document.querySelectorAll('[data-column-filter]').forEach(header => {
    if (header.dataset.columnFilterReady === '1') return;
    const id = header.dataset.columnFilter;
    const type = header.dataset.filterType || 'search';
    const label = header.textContent.trim();
    const filterLabel = header.dataset.filterLabel || `按${label}筛选`;
    const emptyValue = header.dataset.filterEmptyValue || '';
    const inputmode = header.dataset.filterInputmode ? ` inputmode="${attrEsc(header.dataset.filterInputmode)}"` : '';
    const placeholder = header.dataset.filterPlaceholder ? ` placeholder="${attrEsc(header.dataset.filterPlaceholder)}"` : '';
    const trigger = `<button type="button" class="column-filter-trigger" data-column-filter-trigger aria-expanded="false" aria-label="${attrEsc(filterLabel)}"><span class="column-filter-trigger-label">${esc(label)}</span>${columnFilterIcon(type)}</button>`;
    header.dataset.columnFilterReady = '1';
    header.dataset.filterTitle = label;
    if (type === 'search') {
      header.innerHTML = `${trigger}
        <div class="column-filter-search" data-column-filter-search>
          <svg class="column-filter-search-icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="3.75"></circle><path d="m10 10 3 3"></path></svg>
          <input id="${attrEsc(id)}" type="search"${inputmode}${placeholder} aria-label="${attrEsc(filterLabel)}" autocomplete="off">
          <button type="button" class="column-filter-clear-inline" data-clear-column-filter aria-label="清空${attrEsc(label)}筛选" title="清空">×</button>
        </div>`;
      return;
    }
    if (type === 'select') {
      const multiple = header.dataset.filterMultiple === 'true' || header.closest('table')?.dataset.filterMultiple === 'true';
      header.innerHTML = `${trigger}
        <select id="${attrEsc(id)}" class="column-filter-native" hidden${multiple ? ' multiple' : ''} tabindex="-1" aria-hidden="true"><option value="${attrEsc(emptyValue)}" selected>全部</option></select>
        <div class="column-filter-popover column-filter-popover--select" role="menu" aria-label="${attrEsc(filterLabel)}">
          <div class="column-filter-options" data-column-filter-options></div>
          ${multiple ? '<div class="column-filter-multiple-footer"><span>可多选</span><button type="button" data-close-column-filter>完成</button></div>' : ''}
        </div>`;
      header.querySelector('[data-column-filter-trigger]')?.setAttribute('aria-haspopup', 'menu');
      renderColumnFilterOptions(document.getElementById(id));
      return;
    }
    const endId = header.dataset.filterEndId || '';
    const isRange = type === 'date-range' && endId;
    header.innerHTML = `${trigger}
      <div class="column-filter-popover column-filter-popover--date${isRange ? ' column-filter-popover--range' : ''}" role="dialog" aria-label="${attrEsc(filterLabel)}">
        <label class="column-filter-date-field"><span>${isRange ? '从' : '选择日期'}</span><input id="${attrEsc(id)}" type="date" aria-label="${attrEsc(filterLabel)}${isRange ? '开始' : ''}"></label>
        ${isRange ? `<label class="column-filter-date-field"><span>至</span><input id="${attrEsc(endId)}" type="date" aria-label="${attrEsc(filterLabel)}结束"></label>` : ''}
        <button type="button" class="column-filter-date-clear" data-clear-column-filter>清除日期</button>
      </div>`;
    header.querySelector('[data-column-filter-trigger]')?.setAttribute('aria-haspopup', 'dialog');
  });

  document.addEventListener('click', event => {
    const chip = event.target.closest('[data-clear-filter-id]');
    if (chip) {
      const control = document.getElementById(chip.dataset.clearFilterId || '');
      clearColumnFilterHeader(control?.closest?.('[data-column-filter]'));
      return;
    }
    const clearAll = event.target.closest('[data-clear-all-column-filters]');
    if (clearAll) {
      document.getElementById(COLUMN_FILTER_RESET_IDS[clearAll.dataset.clearAllColumnFilters])?.click();
      return;
    }
    const trigger = event.target.closest('[data-column-filter-trigger]');
    if (trigger) {
      event.preventDefault();
      event.stopPropagation();
      document.querySelectorAll('.toolbar-overflow[open]').forEach(item => item.removeAttribute('open'));
      closeAccountsV2MoreMenus();
      const header = trigger.closest('.column-filter-header');
      const type = header.dataset.filterType || 'search';
      if (type === 'search') {
        closeColumnFilterPopovers();
        closeColumnFilterSearches(header);
        header.classList.add('is-searching');
        requestAnimationFrame(() => {
          const input = document.getElementById(header.dataset.columnFilter);
          input?.focus({preventScroll:true});
          input?.select();
        });
        return;
      }
      const willOpen = !header.classList.contains('is-filter-open');
      closeColumnFilterSearches();
      closeColumnFilterPopovers(willOpen ? header : null);
      header.classList.toggle('is-filter-open', willOpen);
      trigger.setAttribute('aria-expanded', String(willOpen));
      if (willOpen) {
        requestAnimationFrame(() => {
          if (type === 'select') {
            renderColumnFilterOptions(document.getElementById(header.dataset.columnFilter));
            positionColumnFilterPopover(header);
            header.querySelector('.column-filter-option[aria-checked="true"], .column-filter-option')?.focus({preventScroll:true});
          } else {
            positionColumnFilterPopover(header);
            header.querySelector('.column-filter-date-field input')?.focus({preventScroll:true});
          }
        });
      }
      return;
    }
    const option = event.target.closest('[data-column-filter-option]');
    if (option) {
      event.preventDefault();
      event.stopPropagation();
      const header = option.closest('.column-filter-header');
      const select = document.getElementById(header?.dataset.columnFilter || '');
      if (!select) return;
      const value = option.dataset.columnFilterOption ?? '';
      if (select.multiple) {
        const selected = new Set(columnFilterValue(select).split(',').filter(Boolean));
        if (!value) selected.clear();
        else if (selected.has(value)) selected.delete(value);
        else selected.add(value);
        setColumnFilterValue(select, Array.from(selected).join(','));
      } else select.value = value;
      refreshColumnFilterState(select);
      select.dispatchEvent(new Event('change', {bubbles:true}));
      if (!select.multiple) {
        closeColumnFilterPopovers();
        header.querySelector('[data-column-filter-trigger]')?.focus({preventScroll:true});
      }
      return;
    }
    const done = event.target.closest('[data-close-column-filter]');
    if (done) {
      const header = done.closest('.column-filter-header');
      closeColumnFilterPopovers();
      header?.querySelector('[data-column-filter-trigger]')?.focus({preventScroll:true});
      return;
    }
    const clear = event.target.closest('[data-clear-column-filter]');
    if (clear) {
      event.preventDefault();
      event.stopPropagation();
      const header = clear.closest('.column-filter-header');
      const type = header?.dataset.filterType || 'search';
      clearColumnFilterHeader(header, {focus:type === 'search', close:type !== 'search'});
      return;
    }
    if (!event.target.closest('.column-filter-popover')) closeColumnFilterPopovers();
    if (!event.target.closest('.column-filter-header.is-searching')) closeColumnFilterSearches();
    if (!event.target.closest('.toolbar-overflow')) document.querySelectorAll('.toolbar-overflow[open]').forEach(item => item.removeAttribute('open'));
    else if (event.target.closest('.toolbar-overflow-menu button')) event.target.closest('.toolbar-overflow')?.removeAttribute('open');
  });
  document.addEventListener('keydown', event => {
    const option = event.target.closest?.('[data-column-filter-option]');
    if (option && ['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
      event.preventDefault();
      const options = Array.from(option.closest('[data-column-filter-options]').querySelectorAll('[data-column-filter-option]'));
      const index = options.indexOf(option);
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? options.length - 1
        : (index + (event.key === 'ArrowDown' ? 1 : -1) + options.length) % options.length;
      options[next]?.focus();
      return;
    }
    const search = event.target.closest?.('.column-filter-search input');
    if (search && (event.key === 'Enter' || event.key === 'Escape')) {
      event.preventDefault();
      closeColumnFilterSearches(null, true);
      return;
    }
    if (event.key === 'Escape' && event.target.closest?.('.column-filter-popover')) {
      const header = event.target.closest('.column-filter-header');
      closeColumnFilterPopovers();
      header?.querySelector('[data-column-filter-trigger]')?.focus({preventScroll:true});
    }
  });
  document.addEventListener('input', event => refreshColumnFilterState(event.target), true);
  document.addEventListener('change', event => {
    refreshColumnFilterState(event.target);
    const header = event.target.closest?.('.column-filter-header');
    if (header?.dataset.filterType === 'date') closeColumnFilterPopovers();
  }, true);
  window.addEventListener('resize', () => closeColumnFilterPopovers());
  window.addEventListener('scroll', event => {
    if (event.target?.closest?.('.column-filter-options')) return;
    closeColumnFilterPopovers();
    closeColumnFilterSearches();
  }, true);
  refreshColumnFilterStates();
}
