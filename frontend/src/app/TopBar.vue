<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';

defineProps<{
  title: string;
  description: string;
  sidebarOpen: boolean;
  canGoBack: boolean;
}>();

const emit = defineEmits<{
  toggleSidebar: [];
  goBack: [];
}>();

const clockText = ref('');
let clockTimer: ReturnType<typeof setInterval> | null = null;

function updateClock(): void {
  clockText.value = new Intl.DateTimeFormat('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
    .format(new Date())
    .replace('/', ' / ');
}

onMounted(() => {
  updateClock();
  clockTimer = setInterval(updateClock, 30000);
});

onBeforeUnmount(() => {
  if (clockTimer) {
    clearInterval(clockTimer);
    clockTimer = null;
  }
});
</script>

<template>
  <header class="app-topbar">
    <div class="topbar-leading">
      <button
        id="mobileNavToggle"
        type="button"
        class="mobile-nav-toggle"
        aria-label="打开导航"
        :aria-expanded="sidebarOpen ? 'true' : 'false'"
        @click="emit('toggleSidebar')"
      >
        <svg viewBox="0 0 24 24" stroke-width="1.8" stroke-linecap="round">
          <path d="M4 7h16M4 12h16M4 17h16" />
        </svg>
      </button>
      <button
        id="navHistoryBack"
        type="button"
        class="nav-history-back"
        aria-label="返回上一个菜单"
        title="返回上一个菜单"
        :disabled="!canGoBack"
        @click="emit('goBack')"
      >
        <svg
          viewBox="0 0 24 24"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M19 12H5" />
          <path d="m12 19-7-7 7-7" />
        </svg>
      </button>
    </div>
    <div class="topbar-heading">
      <div class="topbar-eyebrow">运营工作台</div>
      <div class="topbar-title-row">
        <h1 id="topbarTitle" class="topbar-title">{{ title }}</h1>
        <span id="topbarDescription" class="topbar-description">{{ description }}</span>
      </div>
    </div>
    <div class="topbar-actions">
      <span id="topbarClock" class="topbar-clock">{{ clockText }}</span>
      <span class="system-health" title="WebUI 服务运行正常">
        <span class="system-health-dot" aria-hidden="true"></span>
        <span>服务在线</span>
      </span>
    </div>
  </header>
</template>
