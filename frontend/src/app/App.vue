<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { fetchAuthSession, logoutSession } from '../api/auth';
import { onUnauthorized } from '../api/client';
import AppConfirmDialog from '../shared/AppConfirmDialog.vue';
import { notifyToast } from '../shared/toast';
import { dismissAllToasts } from '../shared/toastStore';
import ConsoleShell from './ConsoleShell.vue';
import LoginView from './LoginView.vue';
import ToastStack from './ToastStack.vue';

export type InitialAuthMode = 'console' | 'login' | 'auto';

const props = withDefaults(
  defineProps<{
    initialAuthMode?: InitialAuthMode;
    nextUrl?: string;
    initialLoginError?: string;
    loginUrl?: string;
  }>(),
  {
    initialAuthMode: 'auto',
    nextUrl: '/',
    initialLoginError: '',
    loginUrl: '/login',
  },
);

const authState = ref<'checking' | 'login' | 'console'>(
  props.initialAuthMode === 'console' ? 'console' : props.initialAuthMode === 'login' ? 'login' : 'checking',
);
const loginError = ref(props.initialLoginError);
const nextTarget = ref(props.nextUrl);
let unsubscribe401: (() => void) | null = null;

function onAuthenticated(targetUrl: string): void {
  const cleanTarget = String(targetUrl || '/').trim() || '/';
  if (cleanTarget === '/' || cleanTarget.startsWith('/#')) {
    const hash = cleanTarget.startsWith('/#') ? cleanTarget.slice(1) : '';
    window.history.replaceState(null, '', `/${hash}`);
    document.title = 'GPT 注册控制台';
    loginError.value = '';
    authState.value = 'console';
    return;
  }
  window.location.assign(cleanTarget);
}

async function onLogout(): Promise<void> {
  dismissAllToasts();
  try {
    await logoutSession();
  } catch {
    // 会话失效或网络中断时也切回登录页，防止保留未授权页面状态。
  }
  nextTarget.value = '/';
  loginError.value = '';
  window.history.replaceState(null, '', '/login');
  document.title = 'Turb Console · 安全登录';
  authState.value = 'login';
}

onMounted(async () => {
  unsubscribe401 = onUnauthorized(() => {
    if (authState.value !== 'console') return;
    authState.value = 'login';
    loginError.value = '';
    nextTarget.value = `${window.location.pathname}${window.location.search}${window.location.hash}` || '/';
    window.history.replaceState(null, '', '/login');
    document.title = 'Turb Console · 安全登录';
    notifyToast('登录已失效，请重新登录', { tone: 'warning' });
  });

  if (authState.value === 'checking') {
    try {
      const session = await fetchAuthSession();
      authState.value = session.authenticated ? 'console' : 'login';
    } catch {
      authState.value = 'login';
    }
  }
});

onBeforeUnmount(() => {
  unsubscribe401?.();
  unsubscribe401 = null;
});
</script>

<template>
  <LoginView
    v-if="authState === 'login'"
    :initial-error="loginError"
    :next-url="nextTarget"
    :login-url="loginUrl"
    @authenticated="onAuthenticated"
  />
  <ConsoleShell v-else-if="authState === 'console'" @logout="onLogout" />
  <div v-else class="spa-auth-checking" role="status" aria-live="polite">正在检查登录状态…</div>
  <ToastStack />
  <AppConfirmDialog />
</template>
