import { computed, useTemplateRef } from 'vue';

export interface TeamTableSelection {
  label: string;
  checked: boolean;
  indeterminate: boolean;
  disabled: boolean;
}

export function useTeamTableTools(
  props: { pageSelected: boolean; pageIndeterminate: boolean },
  label: string,
  disabled: () => boolean,
) {
  // 工具栏只在卡片布局挂载插槽。用插槽节点承接原筛选按钮，避免生成两套弹层。
  const mobileFilters = useTemplateRef<HTMLElement>('mobileFilters');
  const selection = computed<TeamTableSelection>(() => ({
    label,
    checked: props.pageSelected,
    indeterminate: props.pageIndeterminate,
    disabled: disabled(),
  }));
  return { mobileFilters, selection };
}
