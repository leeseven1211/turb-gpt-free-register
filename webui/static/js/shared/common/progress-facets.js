function taskProgressStatusLabel(value) {
  const key = String(value || 'pending').trim().toLowerCase();
  return TASK_PROGRESS_STATUS_LABELS[key] || LIST_FACET_LABELS.status?.[key] || key || '状态记录缺失';
}

function taskProgressStepStatus(step) {
  return String(step?.display_status || step?.state || 'pending').trim().toLowerCase();
}

function taskDebugPauseSummary(pause) {
  if (pause?.state !== 'paused') return '';
  return `调试暂停 · 等待结束调试${pause.paused_at ? ` · 暂停于 ${formatDateTime(pause.paused_at)}` : ' · 暂停时间未记录'}${pause.hold_until ? ` · 保留至 ${formatDateTime(pause.hold_until)}` : ''}`;
}

function taskProgressVisibleSteps(steps) {
  return (Array.isArray(steps) ? steps : []).filter(step => taskProgressStepStatus(step) !== 'skipped');
}

function taskProgressCompactLabel(step) {
  return {authenticate:'登录验证', set_twofa:'配置 2FA'}[step?.id || step?.key]
    || step?.label || step?.name || step?.id || step?.key || '步骤';
}

function taskProgressStepDuration(step, now = Date.now()) {
  const start = Date.parse(step?.started_at || '');
  const end = Date.parse(step?.completed_at || '');
  const running = taskProgressStepStatus(step) === 'running';
  const paused = taskProgressStepStatus(step) === 'debug_paused';
  const pausedAt = Date.parse(step?.debug_pause?.paused_at || '');
  const recorded = step?.duration_ms == null || step.duration_ms === '' ? NaN : Number(step.duration_ms);
  const ms = paused ? Number.isFinite(start) && Number.isFinite(pausedAt) ? pausedAt - start : NaN
    : running && Number.isFinite(start) ? now - start
    : Number.isFinite(recorded) ? recorded : Number.isFinite(start) && Number.isFinite(end) ? end - start : NaN;
  if (!Number.isFinite(ms) || ms < 0) return '—';
  const seconds = Math.round(ms / 100) / 10;
  if (seconds < 60) return `${seconds}秒`;
  const whole = Math.floor(seconds);
  if (whole < 3600) return `${Math.floor(whole / 60)}分${whole % 60}秒`;
  return `${Math.floor(whole / 3600)}时${Math.floor(whole % 3600 / 60)}分`;
}

function taskProgressStepTooltip(step) {
  const attempts = Array.isArray(step?.attempts) ? step.attempts : [];
  const children = Array.isArray(step?.children) ? step.children : [];
  const stageLabel = attempt => attempt.raw_stage_label
    || children.find(child => child.id === attempt.raw_stage)?.label || attempt.raw_stage || '阶段';
  const observedStages = [...new Set(attempts.map(stageLabel))];
  return [
    `${step?.label || step?.name || step?.id || step?.key || '步骤'} · ${taskProgressStatusLabel(taskProgressStepStatus(step))}`,
    taskDebugPauseSummary(step?.debug_pause),
    step?.reason || step?.message || step?.detail || '',
    `开始：${step?.started_at ? formatDateTime(step.started_at) : '—'}`,
    `结束：${step?.completed_at ? formatDateTime(step.completed_at) : '—'}`,
    `耗时：${taskProgressStepDuration(step)}`,
    observedStages.length ? `已记录阶段：${observedStages.join('、')}` : '',
    children.length ? `\n子步骤（${children.length}）` : '',
    ...children.map(child => `${child.label || child.id} · ${taskProgressStatusLabel(taskProgressStepStatus(child))} · ${taskProgressStepDuration(child)}${child.reason || child.message ? `\n${child.reason || child.message}` : ''}`),
    attempts.length ? `\n阶段事件（${attempts.length} 条）` : '',
    ...attempts.map((attempt, index) => `${index + 1}. ${stageLabel(attempt)} · ${taskProgressStatusLabel(taskProgressStepStatus(attempt))}${attempt.created_at ? ` · ${formatDateTime(attempt.created_at)}` : attempt.event_time_known === false ? ' · 发生时间未记录' : ''}${attempt.message ? `\n${attempt.message}` : ''}`),
    '\n点击步骤查看对应日志',
  ].filter(Boolean).join('\n');
}

function taskProgressStepMatches(step, filter) {
  if (!filter) return true;
  const wanted = String(filter);
  const stepId = String(step?.id || step?.step_id || '');
  const rawStages = Array.isArray(step?.raw_stages) ? step.raw_stages.map(String) : [];
  return stepId === wanted || rawStages.includes(wanted);
}

function facetLabel(group, value) {
  const key = String(value || '').toLowerCase();
  if (group === 'plan') return key === 'unqueried' ? '未查询' : key ? key.charAt(0).toUpperCase() + key.slice(1) : '-';
  if (group === 'quota' && key.includes('+')) return key.split('+').map(kind => LIST_FACET_LABELS.quota[kind] || kind).join(' + ');
  return LIST_FACET_LABELS[group]?.[key] || key || '-';
}

function syncFacetSelect(id, items, {group='', allValue='', allLabel='全部', values=[], preserveSelected=false} = {}) {
  const select = document.getElementById(id);
  if (!select) return;
  if (select.dataset) select.dataset.facetGroup = group;
  const current = columnFilterValue(select);
  const sourceRows = Array.isArray(items) ? items : [];
  const dataRows = sourceRows.filter(item => {
    const value = String(item?.value || '').trim();
    return value && Number(item?.count || 0) > 0;
  });
  // 账号联动筛选允许组合暂时无匹配，保留已选条件供用户继续调整。
  if (preserveSelected) {
    current.split(',').filter(value => value && value !== allValue).forEach(value => {
      if (!dataRows.some(item => String(item.value) === value)) dataRows.push({value, count: 0});
    });
  }
  const counts = new Map(dataRows.map(item => [String(item.value), Number(item.count || 0)]));
  const labels = new Map(dataRows.map(item => [String(item.value), item.label]));
  const orderedValues = Array.isArray(values)
    ? values.map(String).filter(value => counts.has(value))
    : [];
  const rows = orderedValues.length
    ? orderedValues.map(value => ({value, count: counts.get(value) || 0}))
      .concat(dataRows.filter(item => !orderedValues.includes(String(item.value))))
    : dataRows;
  const options = [{value: allValue, label: allLabel}].concat(rows.map(item => ({
    value: String(item.value || ''),
    label: `${labels.get(String(item.value)) || facetLabel(group, item.value)} · ${Number(item.count || 0)}`,
  })));
  select.innerHTML = options.map(item => `<option value="${attrEsc(item.value)}">${esc(item.label)}</option>`).join('');
  const available = new Set(options.map(item => item.value));
  const retained = select.multiple
    ? current.split(',').filter(value => available.has(value)).join(',')
    : available.has(current) ? current : allValue;
  setColumnFilterValue(select, retained);
  refreshColumnFilterState(select);
  renderColumnFilterOptions(select);
}

function columnFilterValue(control) {
  if (control?.multiple) {
    return Array.from(control.selectedOptions).map(option => option.value).filter(Boolean).sort().join(',');
  }
  return control?.value || '';
}

function setColumnFilterValue(control, value) {
  if (!control) return;
  if (!control.multiple) {
    control.value = value;
    return;
  }
  const selected = new Set(String(value || '').split(',').filter(Boolean));
  Array.from(control.options).forEach(option => {
    option.selected = option.value ? selected.has(option.value) : selected.size === 0;
  });
}
