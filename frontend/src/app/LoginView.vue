<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { loginWithAuthCode } from '../api/auth';
import './loginView.css';
import './loginViewResponsive.css';

const AUTH_STORAGE_KEY = 'webui_auth_code';

const props = withDefaults(
  defineProps<{
    initialError?: string;
    nextUrl?: string;
    loginUrl?: string;
  }>(),
  {
    initialError: '',
    nextUrl: '/',
    loginUrl: '/login',
  },
);

const emit = defineEmits<{ authenticated: [string] }>();

const authCode = ref('');
const remember = ref(false);
const showCode = ref(false);
const submitting = ref(false);
const errorText = ref(props.initialError);
const inputRef = ref<HTMLInputElement>();

const dots: ReadonlyArray<{ size: number; opacity: number }> = (() => {
  const rows = 4;
  const cols = 6;
  const rowMid = (rows - 1) / 2;
  const colMid = (cols - 1) / 2;
  const distances: number[] = [];
  let maxDist = 0;
  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const dist = Math.hypot(r - rowMid, c - colMid);
      maxDist = Math.max(maxDist, dist);
      distances.push(dist);
    }
  }
  return distances.map((dist) => {
    const t = maxDist > 0 ? dist / maxDist : 0;
    return { size: 7.5 - t * 3.5, opacity: 0.55 - t * 0.3 };
  });
})();

onMounted(() => {
  const saved = localStorage.getItem(AUTH_STORAGE_KEY) || '';
  if (saved) {
    authCode.value = saved;
    remember.value = true;
  }
  inputRef.value?.focus({ preventScroll: true });
});

async function submit(): Promise<void> {
  if (submitting.value) return;
  if (remember.value) localStorage.setItem(AUTH_STORAGE_KEY, authCode.value || '');
  else localStorage.removeItem(AUTH_STORAGE_KEY);
  errorText.value = '';
  submitting.value = true;
  try {
    await loginWithAuthCode(authCode.value, remember.value);
    emit('authenticated', props.nextUrl);
  } catch (error) {
    errorText.value = error instanceof Error && error.message ? error.message : '授权码错误';
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div class="login-screen">
    <div class="bg" aria-hidden="true">
      <div class="bg-quarter-bl"></div>
      <div class="bg-circle bg-circle--tl"></div>
      <div class="bg-circle bg-circle--br"></div>
      <div class="bg-dots bg-dots--tl">
        <span
          v-for="(dot, idx) in dots"
          :key="`tl-${idx}`"
          :style="{ width: `${dot.size}px`, height: `${dot.size}px`, opacity: dot.opacity }"
        />
      </div>
      <div class="bg-dots bg-dots--br">
        <span
          v-for="(dot, idx) in dots"
          :key="`br-${idx}`"
          :style="{ width: `${dot.size}px`, height: `${dot.size}px`, opacity: dot.opacity }"
        />
      </div>
    </div>

    <div class="page">
      <div class="brand">
        <svg
          class="brand-icon"
          viewBox="0 0 44 48"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="logoGrad" x1="10" y1="4" x2="34" y2="44" gradientUnits="userSpaceOnUse">
              <stop stop-color="#5b5ce2" />
              <stop offset="1" stop-color="#7c5cff" />
            </linearGradient>
          </defs>
          <path d="M22 3L38.928 12.75V35.25L22 45L5.072 35.25V12.75L22 3Z" fill="url(#logoGrad)" />
          <path
            d="M22 13L30.928 18.25V29.75L22 35L13.072 29.75V18.25L22 13Z"
            fill="white"
            fill-opacity="0.92"
          />
        </svg>
        <span class="brand-copy">
          <span class="brand-title">Turb Console</span>
          <span class="brand-subtitle">自动化运营台</span>
        </span>
      </div>

      <form
        class="card"
        method="post"
        :action="loginUrl"
        aria-describedby="loginDescription"
        @submit.prevent="submit"
      >
        <h1>安全访问</h1>
        <p id="loginDescription" class="desc">请输入启动命令或配置文件中设置的授权码</p>
        <div v-if="errorText" class="err" role="alert">{{ errorText }}</div>

        <div class="field">
          <label class="sr-only" for="authCodeInput">授权码</label>
          <div class="input-wrap">
            <svg
              class="input-icon"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path
                d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"
              />
            </svg>
            <input
              id="authCodeInput"
              ref="inputRef"
              v-model="authCode"
              name="auth_code"
              :type="showCode ? 'text' : 'password'"
              autocomplete="current-password"
              required
              placeholder="请输入授权码"
            />
            <button
              id="togglePassword"
              type="button"
              class="toggle-password"
              :class="{ 'is-visible': showCode }"
              :aria-label="showCode ? '隐藏授权码' : '显示授权码'"
              title="显示/隐藏"
              @click="showCode = !showCode"
            >
              <svg
                v-if="!showCode"
                class="icon-show"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                <circle cx="12" cy="12" r="3" />
              </svg>
              <svg
                v-else
                class="icon-hide"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94" />
                <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19" />
                <path d="M14.12 14.12a3 3 0 1 1-4.24-4.24" />
                <line x1="1" y1="1" x2="23" y2="23" />
              </svg>
            </button>
          </div>
          <label class="remember">
            <input id="rememberAuthCode" v-model="remember" name="remember" type="checkbox" value="1" />
            记住授权码
          </label>
        </div>

        <input name="next" type="hidden" :value="nextUrl" />
        <button id="loginSubmit" class="submit" type="submit" :disabled="submitting">
          {{ submitting ? '验证中…' : '进入控制台' }}
        </button>
      </form>
      <div class="security-note">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect x="4" y="10" width="16" height="11" rx="2" />
          <path d="M8 10V7a4 4 0 0 1 8 0v3" />
        </svg>
        <span>本地安全访问 · 授权码仅用于控制台鉴权</span>
      </div>
    </div>
  </div>
</template>
