import { computed, onBeforeUnmount, watch } from 'vue';
import type { ConfigDraftOwner, ConfigOption } from '../contracts';
import type { ConfigActions, PollingAction } from '../configActions';
import { display, objects, record } from './configToolPresentation';

type ConfigTool = 'roxy' | 'proxy' | 'butler' | 'sentinel' | 'sub2api' | 'c2a' | 'concurrency';

interface ConfigToolContext {
  owner: ConfigDraftOwner;
  actions: ConfigActions;
  tool: ConfigTool;
  active: boolean;
}

export function useConfigToolPresentation(props: ConfigToolContext) {
  const state = computed(() => props.actions.states[props.tool]);
  const busy = computed(() => state.value.loading || state.value.posting);

  const workspaceSelection = computed(
    () =>
      `${props.owner.readField('ROXY_WORKSPACE_ID') || ''}::${props.owner.readField('ROXY_PROJECT_ID') || ''}`,
  );

  const roxyWorkspaceOptions = computed<ConfigOption[]>(() =>
    props.actions.roxyWorkspaces.value.map((item) => ({
      value: `${item.id}::${item.projectId}`,
      label: item.label,
    })),
  );

  const roxyEmptyLabel = computed(
    () => `当前团队：${props.owner.readField('ROXY_WORKSPACE_ID') || '未设置'}`,
  );

  function selectWorkspaceValues(values: string[]) {
    const next = values[0] || '';
    const selected = props.actions.roxyWorkspaces.value.find(
      (item) => `${item.id}::${item.projectId}` === next,
    );
    if (!selected) return;
    props.owner.setField('ROXY_WORKSPACE_ID', selected.id);
    props.owner.setField('ROXY_PROJECT_ID', selected.projectId);
  }

  function saveWorkspace() {
    return props.actions.saveRoxySelection(
      String(props.owner.readField('ROXY_WORKSPACE_ID') || ''),
      String(props.owner.readField('ROXY_PROJECT_ID') || ''),
    );
  }

  const selectedWorkspace = computed(() =>
    props.actions.roxyWorkspaces.value.some(
      (item) => `${item.id}::${item.projectId}` === workspaceSelection.value,
    ),
  );

  const roxyBlockedField = computed(() =>
    props.tool === 'roxy'
      ? ['ROXY_WORKSPACE_ID', 'ROXY_PROJECT_ID']
          .map((key) => props.owner.field(key))
          .find((field) => field?.readonly || field?.editable === false)
      : undefined,
  );
  const unavailable = computed(() =>
    roxyBlockedField.value ? roxyBlockedField.value.reason || '当前部署不可编辑 Roxy 团队与项目。' : '',
  );

  let observing: PollingAction | undefined;
  watch(
    () => [props.tool, props.active] as const,
    ([tool, active]) => {
      if (observing) props.actions.setVisible(observing, false);
      observing = tool === 'sentinel' || tool === 'concurrency' ? tool : undefined;
      if (observing) props.actions.setVisible(observing, active);
    },
    { immediate: true },
  );
  onBeforeUnmount(() => {
    if (observing) props.actions.setVisible(observing, false);
  });

  const candidate = computed(() => record(state.value.snapshot?.candidate));
  const builtin = computed(() => record(state.value.snapshot?.builtin));
  const comparison = computed(
    () =>
      ({
        not_checked: '尚未检查',
        same: '同当前一致',
        version_changed: '发现新版本',
        content_changed: '同版本内容变化',
        unknown: '暂无法比较',
      })[display(state.value.snapshot?.comparison)] || '暂无法比较',
  );
  const staticStatus = (value: unknown) =>
    value === 'static_markers_present'
      ? '通过（未运行验证）'
      : value === 'needs_adaptation'
        ? '需要适配'
        : '尚未检查';
  const checkedAt = computed(() => {
    const seconds = Number(state.value.snapshot?.last_checked_at);
    return seconds > 0 && Number.isFinite(seconds)
      ? new Date(seconds * 1000).toLocaleString('zh-CN', { hour12: false })
      : '尚未检查';
  });

  const concurrencyTypes = computed(() => objects(state.value.snapshot?.types));
  const details = computed(() =>
    objects(state.value.snapshot?.batches).map((item) => ({
      label: display(item.label || item.key || item.id || item.batch_id, '当前'),
      occupied: item.occupied ?? item.active ?? 0,
      limit: item.limit ?? '—',
    })),
  );
  const preview = computed(() => props.actions.states.concurrencyPreview);

  const globalLimit = () => record(state.value.snapshot?.global).limit;
  const isTypeLimitedByGlobal = (key: unknown) =>
    Number(props.owner.readField(display(key))) > Number(globalLimit());

  return {
    state,
    busy,
    selectWorkspaceValues,
    saveWorkspace,
    // 按视图传递计算引用，分支渲染时才读取对应值。
    roxy: { workspaceSelection, roxyWorkspaceOptions, roxyEmptyLabel, selectedWorkspace, unavailable },
    sentinel: { candidate, builtin, comparison, staticStatus, checkedAt },
    concurrency: { concurrencyTypes, details, preview, globalLimit, isTypeLimitedByGlobal },
  };
}
