<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, watch } from 'vue';
import { confirmDialog } from '../../shared/dialogService';
import type { NotifyFn } from '../../shared/toast';
import type { ConfigDraftOwner } from './contracts';
import type { ConfigActions } from './configActions';
import ConfigNavigation from './ConfigNavigation.vue';
import ConfigSettingsSection from './ConfigSettingsSection.vue';
import { useConfigNavigation } from './useConfigNavigation';
import './config.css';

const props = withDefaults(
  defineProps<{
    owner: ConfigDraftOwner;
    actions: ConfigActions;
    active?: boolean;
    notify?: NotifyFn;
    confirm?: (message: string) => boolean | Promise<boolean>;
    onDirtyCountChange?: (count: number) => void;
  }>(),
  {
    active: true,
  },
);

const {
  query,
  current,
  root,
  isSearching,
  domainNames,
  sections,
  fields,
  groups,
  selectMenu,
  selectDomain,
  selectSection,
  search,
  focusField,
  syncFields,
} = useConfigNavigation(props);

const errors = computed(() => Object.entries(props.owner.fieldErrors));

async function discard() {
  if (
    props.owner.dirtyCount.value &&
    (await (props.confirm ?? confirmDialog)('确定撤销全部未保存的配置修改？'))
  ) {
    props.owner.reset();
  }
}

function protectDraft(event: BeforeUnloadEvent) {
  if (props.owner.dirtyCount.value) {
    event.preventDefault();
    event.returnValue = '';
  }
}

async function save() {
  const result = await props.owner.saveAll({ notify: props.notify });
  if (result.status === 'validation-error') {
    const key = Object.keys(result.fields || {})[0];
    if (key) props.owner.navigateField(key);
  }
}

watch(
  () => props.owner.navigationTarget.value,
  (target) => {
    if (target) void focusField(target.key);
  },
);

watch(
  () => props.active,
  (active) => props.actions.setPageActive(active),
  { immediate: true },
);

onBeforeUnmount(() => {
  props.actions.setPageActive(false);
  window.removeEventListener('beforeunload', protectDraft);
});

watch(() => props.owner.fields.value, syncFields, { immediate: true });
watch(
  () => props.owner.dirtyCount.value,
  (count) => props.onDirtyCountChange?.(count),
  { immediate: true },
);

onMounted(() => {
  window.addEventListener('beforeunload', protectDraft);
  void props.owner.initialize().catch(() => {
    /* 读取失败与重试操作由 owner 暴露。 */
  });
});

defineExpose({ open: selectMenu, focusField });
</script>

<template>
  <div ref="root" class="config-vue-page">
    <p v-if="owner.loading.value" class="config-vue-banner" role="status">正在读取配置…</p>
    <p v-if="owner.refreshError.value" class="config-vue-banner config-vue-error" role="status">
      <span>{{ owner.refreshError.value }}</span>
      <button type="button" @click="owner.refresh({ force: true })">重新读取配置</button>
    </p>
    <div v-if="errors.length" class="config-vue-error-summary" role="alert" tabindex="-1">
      <strong>请检查 {{ errors.length }} 项配置，草稿已保留</strong>
      <ul>
        <li v-for="[key, error] in errors" :key="key">
          <button type="button" @click="owner.navigateField(key)">
            {{ owner.field(key)?.label || key }}：{{ error }}
          </button>
        </li>
      </ul>
    </div>

    <div class="config-vue-layout">
      <ConfigNavigation
        :owner="owner"
        :active="current.menu"
        :query="query"
        @select="selectMenu"
        @search="search"
      />

      <div v-if="current.domain" class="config-vue-content">
        <header class="config-vue-content-header">
          <h2>
            {{
              domainNames.length > 1
                ? current.menu
                : current.domain === '注册与账号'
                  ? '查询套餐'
                  : current.domain
            }}
          </h2>
          <div
            v-show="domainNames.length > 1"
            class="config-vue-tabs config-vue-domains"
            role="group"
            :aria-label="`${current.menu}配置领域`"
          >
            <button
              v-for="domain in domainNames"
              :key="domain"
              type="button"
              :data-config-domain-v2="domain"
              :aria-pressed="current.domain === domain"
              @click="selectDomain(domain)"
            >
              {{ domain === '注册与账号' ? '查询套餐' : domain }}
            </button>
          </div>
          <div
            v-if="sections.length"
            class="config-vue-tabs config-vue-subsections"
            role="group"
            :aria-label="`${current.domain}配置分类`"
          >
            <button
              v-for="section in sections"
              :key="section"
              type="button"
              :data-config-subsection="section"
              :aria-pressed="current.section === section"
              @click="selectSection(section)"
            >
              {{ section }}
            </button>
          </div>
        </header>

        <ConfigSettingsSection
          :owner="owner"
          :actions="actions"
          :active="active"
          :current="current"
          :fields="fields"
          :groups="groups"
          :is-searching="isSearching"
        />
      </div>
    </div>

    <div v-if="owner.dirtyCount.value > 0 || owner.saving.value" class="config-vue-savebar">
      <div class="config-vue-save-state" role="status" aria-live="polite">
        <strong>
          {{
            errors.length
              ? '请检查标记的配置项'
              : owner.saving.value
                ? '正在保存配置…'
                : `${owner.dirtyCount.value} 项待保存`
          }}
        </strong>
        <span v-if="errors.length">请修正标红项后重新保存</span>
        <span v-else-if="owner.dirtyCount.value">草稿仅保留在当前页面，点击右侧按钮保存全部修改</span>
      </div>
      <div class="config-vue-save-actions">
        <button type="button" :disabled="!owner.dirtyCount.value || owner.saving.value" @click="discard">
          撤销修改
        </button>
        <button
          type="button"
          class="primary"
          :disabled="!owner.dirtyCount.value || owner.saving.value"
          @click="save"
        >
          {{ owner.saving.value ? '正在保存…' : '保存全部配置' }}
        </button>
      </div>
    </div>
  </div>
</template>
