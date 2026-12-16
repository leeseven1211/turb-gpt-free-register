<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue';
import type { AccountActionContext } from './useAccounts';
import {
  ACCOUNT_QUICK_ACTIONS,
  ACCOUNT_GLOBAL_TOOL_SECTIONS,
  ACCOUNT_TOOLBAR_BUTTONS,
  ACCOUNT_TOOLBAR_SECTIONS,
  accountToolbarButtons,
  type AccountToolbarButton,
  type AccountToolbarCapabilities,
  type AccountToolbarInvoke,
  type AccountToolbarState,
} from './accountToolbar';
const props = defineProps<{
  state: AccountToolbarState;
  capabilities: AccountToolbarCapabilities;
  getContext: () => AccountActionContext;
  invoke: AccountToolbarInvoke;
  notify?: (message: string) => void;
  onClearSelection?: () => void;
}>();
const toolbar = ref<HTMLElement>(),
  more = ref<HTMLDetailsElement>(),
  summary = ref<HTMLElement>();
const tools = ref<HTMLDetailsElement>(),
  toolsSummary = ref<HTMLElement>();
const sections = computed(() =>
  ACCOUNT_TOOLBAR_SECTIONS.map((title) => ({
    title,
    items: accountToolbarButtons(props.state.mixedArchive).filter(
      (item) => item.scope === 'batch' && item.section === title,
    ),
  })),
);
const globalSections = computed(() =>
  ACCOUNT_GLOBAL_TOOL_SECTIONS.map((title) => ({
    title,
    items: ACCOUNT_TOOLBAR_BUTTONS.filter((item) => item.scope === 'global' && item.section === title),
  })),
);
const pending = shallowRef<ReadonlySet<string>>(new Set());
const gate = (item: AccountToolbarButton) => (item.feature ? props.capabilities[item.feature] : undefined);
const unavailable = (item: AccountToolbarButton) => gate(item)?.enabled === false;
const disabled = (item: AccountToolbarButton) =>
  (item.selection && props.state.selectedCount === 0) ||
  pending.value.has(item.action) ||
  !!props.state.pending?.[item.action];
const label = (item: AccountToolbarButton) =>
  props.state.labels?.[item.action] ||
  (item.id === 'btnArchiveSelectedAccountsV2' && props.state.archived ? '恢复选中' : item.label);
const baseTitle = (item: AccountToolbarButton) =>
  item.id === 'btnArchiveSelectedAccountsV2' && props.state.archived ? '解除选中账号的归档标记' : item.title;
function buttonAttributes(item: AccountToolbarButton) {
  const capability = gate(item);
  const unavailable = capability?.enabled === false;
  return {
    class: [item.className, { 'feature-unavailable': unavailable }],
    disabled: disabled(item),
    title: unavailable ? `不可用：${capability.reason || '缺少必要配置'}` : baseTitle(item),
    'data-feature': capability ? item.feature : undefined,
    'data-feature-base-title': capability ? baseTitle(item) : undefined,
    'aria-disabled': capability ? unavailable : undefined,
  };
}
function dismiss(kind: 'more' | 'tools', event: KeyboardEvent) {
  const menu = kind === 'more' ? more.value : tools.value;
  const trigger = kind === 'more' ? summary.value : toolsSummary.value;
  if (!menu?.open) return;
  event.preventDefault();
  event.stopPropagation();
  menu.open = false;
  trigger?.focus({ preventScroll: true });
}
function fitMenu(target?: HTMLDetailsElement) {
  const anchor = toolbar.value?.closest('.ac-toolbar');
  const viewport = anchor?.ownerDocument.defaultView;
  if (!viewport || !anchor) return;
  const bottom = anchor.getBoundingClientRect().bottom;
  const maxHeight = `${Math.max(0, viewport.innerHeight - bottom - 12)}px`;
  for (const menu of target ? [target] : [more.value, tools.value]) {
    if (menu?.open) menu.style.setProperty('--ac-batch-menu-height', maxHeight);
  }
}
function onToggle(kind: 'more' | 'tools') {
  if (kind === 'more' && more.value?.open && tools.value?.open) tools.value.open = false;
  if (kind === 'tools' && tools.value?.open && more.value?.open) more.value.open = false;
  fitMenu(kind === 'more' ? more.value : tools.value);
}
function onDocumentClick(event: MouseEvent) {
  const node = event.target as Node | null;
  const action = node instanceof Element && node.closest('.toolbar-overflow-menu button');
  for (const menu of [more.value, tools.value]) {
    if (menu?.open && (action || !menu.contains(node))) menu.open = false;
  }
}
const onViewportChange = () => fitMenu();
async function triggerAction(item: AccountToolbarButton, event: MouseEvent) {
  const trigger = event.currentTarget as HTMLButtonElement;
  if (
    disabled(item) ||
    unavailable(item) ||
    trigger.disabled ||
    trigger.getAttribute('aria-disabled') === 'true'
  )
    return;
  pending.value = new Set([...pending.value, item.action]);
  try {
    await props.invoke(item.action, props.getContext(), trigger);
  } catch (error) {
    props.notify?.(error instanceof Error ? error.message : '账号操作失败，请稍后重试。');
  } finally {
    const next = new Set(pending.value);
    next.delete(item.action);
    pending.value = next;
  }
}
let documentOwner: Document | undefined;
onMounted(() => {
  documentOwner = toolbar.value?.ownerDocument;
  const viewport = documentOwner?.defaultView;
  viewport?.addEventListener('resize', onViewportChange);
  viewport?.addEventListener('scroll', onViewportChange, { passive: true });
  documentOwner?.addEventListener('click', onDocumentClick);
});
onBeforeUnmount(() => {
  const viewport = documentOwner?.defaultView;
  viewport?.removeEventListener('resize', onViewportChange);
  viewport?.removeEventListener('scroll', onViewportChange);
  documentOwner?.removeEventListener('click', onDocumentClick);
});
</script>
<template>
  <div class="accounts-command-deck" id="accountsCommandDeck">
    <div
      ref="toolbar"
      class="jobs-toolbar-v2 list-action-toolbar"
      id="accountsToolbarV2"
      :class="{ 'has-selection': state.selectedCount > 0 }"
    >
      <span class="list-selection-hint" id="accountsSelectedHintV2">{{
        state.selectedCount ? `已选 ${state.selectedCount} 个` : '选择账号后批量操作'
      }}</span>
      <button
        v-if="state.selectedCount > 0 && onClearSelection"
        type="button"
        class="ac-link ac-clear-selection"
        @click="onClearSelection"
      >
        清空
      </button>

      <details
        ref="more"
        class="toolbar-overflow"
        id="accountsMoreActionsV2"
        @toggle="onToggle('more')"
        @keydown.esc="dismiss('more', $event)"
      >
        <summary ref="summary">批量操作</summary>
        <div class="toolbar-overflow-menu">
          <div
            v-for="section in sections"
            :key="section.title"
            class="toolbar-overflow-section toolbar-overflow-section--wide"
            :class="{ 'toolbar-overflow-section--danger': section.title === '标记与高危' }"
          >
            <span class="toolbar-overflow-section-title">{{ section.title }}</span>
            <button
              v-for="item in section.items"
              :key="item.id"
              :id="item.id"
              type="button"
              v-bind="buttonAttributes(item)"
              @click="triggerAction(item, $event)"
            >
              {{ label(item) }}
            </button>
          </div>
        </div>
      </details>

      <div
        class="acc-v2-btn-group account-quick-actions"
        id="accountsQuickActionsV2"
        role="group"
        aria-label="常用账号操作"
        title="固定显示五项常用账号操作"
      >
        <button
          v-for="item in ACCOUNT_QUICK_ACTIONS"
          :key="item.id"
          :data-account-shortcut="item.id"
          type="button"
          v-bind="buttonAttributes(item)"
          @click="triggerAction(item, $event)"
        >
          {{ label(item) }}
        </button>
      </div>

      <details
        ref="tools"
        class="toolbar-overflow toolbar-overflow--tools"
        id="accountsGlobalToolsV2"
        @toggle="onToggle('tools')"
        @keydown.esc="dismiss('tools', $event)"
      >
        <summary ref="toolsSummary">更多工具</summary>
        <div class="toolbar-overflow-menu toolbar-overflow-menu--tools">
          <div
            v-for="section in globalSections"
            :key="section.title"
            class="toolbar-overflow-section"
            :class="{ 'toolbar-overflow-section--danger': section.title === '全局清理' }"
          >
            <span class="toolbar-overflow-section-title">{{ section.title }}</span>
            <button
              v-for="item in section.items"
              :key="item.id"
              :id="item.id"
              type="button"
              v-bind="buttonAttributes(item)"
              @click="triggerAction(item, $event)"
            >
              {{ label(item) }}
            </button>
          </div>
        </div>
      </details>
    </div>
  </div>
</template>
