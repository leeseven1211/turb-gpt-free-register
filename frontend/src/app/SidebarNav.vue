<script setup lang="ts">
import { onMounted, ref } from 'vue';
import SidebarIcon from './SidebarIcon.vue';
import { containVerticalScroll } from './navigation';
import type { ConsoleTab, ModuleWithViews } from './navigationTypes';
import { BULK_SUBNAVS, WORKSPACE_MENU } from './sidebarMenu';

defineProps<{
  activeTab: ConsoleTab;
  moduleViews: Record<ModuleWithViews, string>;
  bulkView: string;
  configDirtyCount: number;
}>();

const emit = defineEmits<{
  selectTab: [ConsoleTab];
  selectView: [ModuleWithViews, string];
  selectBulkView: ['list' | 'create'];
  prefetch: [ConsoleTab];
  logout: [];
}>();

const navEl = ref<HTMLElement>();

function onButtonClick(event: MouseEvent, cb: () => void): void {
  if (event.detail > 0 && event.currentTarget instanceof HTMLButtonElement) {
    event.currentTarget.blur();
  }
  cb();
}

onMounted(() => {
  containVerticalScroll(navEl.value);
});
</script>

<template>
  <aside class="app-sidebar" aria-label="主导航">
    <div class="sidebar-brand">
      <svg
        class="sidebar-brand-icon"
        viewBox="0 0 44 48"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="sidebarLogoGrad" x1="10" y1="4" x2="34" y2="44" gradientUnits="userSpaceOnUse">
            <stop stop-color="#3b66f5" />
            <stop offset="1" stop-color="#7c3aed" />
          </linearGradient>
        </defs>
        <path d="M22 3L38.928 12.75V35.25L22 45L5.072 35.25V12.75L22 3Z" fill="url(#sidebarLogoGrad)" />
        <path
          d="M22 13L30.928 18.25V29.75L22 35L13.072 29.75V18.25L22 13Z"
          fill="white"
          fill-opacity="0.92"
        />
      </svg>
      <span class="sidebar-brand-copy">
        <span class="sidebar-brand-title">Turb Console</span>
        <span class="sidebar-brand-subtitle">自动化运营台</span>
      </span>
    </div>

    <nav ref="navEl" class="sidebar-nav">
      <div class="sidebar-nav-group-label">工作区</div>
      <template v-for="entry in WORKSPACE_MENU" :key="entry.tab">
        <div
          v-if="entry.subnavItems"
          class="sidebar-module"
          :data-sidebar-module="entry.tab"
          :class="{ 'is-open': activeTab === entry.tab }"
        >
          <button
            type="button"
            :data-tab="entry.tab"
            class="sidebar-item"
            :class="{ active: activeTab === entry.tab }"
            :aria-current="activeTab === entry.tab ? 'page' : undefined"
            @pointerenter="emit('prefetch', entry.tab)"
            @click="onButtonClick($event, () => emit('selectTab', entry.tab))"
          >
            <SidebarIcon :name="entry.tab" />
            <span class="sidebar-item-label">{{ entry.label }}</span>
            <span v-if="entry.meta" class="sidebar-item-meta">{{ entry.meta }}</span>
          </button>
          <div v-if="entry.isBulk" class="sidebar-subnav" :aria-label="entry.subnavLabel">
            <button
              v-for="item in BULK_SUBNAVS"
              :key="item.view"
              type="button"
              :class="{ 'is-active': bulkView === item.view }"
              :data-bulk-nav="item.view"
              @click="onButtonClick($event, () => emit('selectBulkView', item.view))"
            >
              {{ item.label }}
            </button>
          </div>
          <div
            v-else
            class="sidebar-subnav"
            :data-module-subnav="entry.moduleName"
            :aria-label="entry.subnavLabel"
          >
            <button
              v-for="item in entry.subnavItems"
              :key="item.view"
              type="button"
              :class="{ 'is-active': moduleViews[entry.moduleName!] === item.view }"
              :data-view="item.view"
              @click="onButtonClick($event, () => emit('selectView', entry.moduleName!, item.view))"
            >
              {{ item.label }}
            </button>
          </div>
        </div>
        <button
          v-else
          type="button"
          :data-tab="entry.tab"
          class="sidebar-item"
          :class="{ active: activeTab === entry.tab }"
          :aria-current="activeTab === entry.tab ? 'page' : undefined"
          @pointerenter="emit('prefetch', entry.tab)"
          @click="onButtonClick($event, () => emit('selectTab', entry.tab))"
        >
          <SidebarIcon :name="entry.tab" />
          <span class="sidebar-item-label">{{ entry.label }}</span>
          <span v-if="entry.meta" class="sidebar-item-meta">{{ entry.meta }}</span>
        </button>
      </template>

      <div class="sidebar-nav-group-label">系统</div>
      <button
        type="button"
        data-tab="config"
        class="sidebar-item"
        :class="{ active: activeTab === 'config' }"
        :aria-current="activeTab === 'config' ? 'page' : undefined"
        @pointerenter="emit('prefetch', 'config')"
        @click="onButtonClick($event, () => emit('selectTab', 'config'))"
      >
        <SidebarIcon name="config" />
        <span class="sidebar-item-label">配置</span>
        <span
          id="configDirtyBadge"
          class="sidebar-item-meta config-dirty-badge"
          :hidden="configDirtyCount <= 0"
        >
          {{ configDirtyCount }}
        </span>
      </button>
    </nav>

    <div class="sidebar-footer">
      <form class="sidebar-logout" method="post" action="/logout" @submit.prevent="emit('logout')">
        <button type="submit">
          <svg
            class="sidebar-footer-icon"
            viewBox="0 0 24 24"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
            <polyline points="16 17 21 12 16 7" />
            <line x1="21" y1="12" x2="9" y2="12" />
          </svg>
          <span>退出登录</span>
        </button>
      </form>
    </div>
  </aside>
</template>
