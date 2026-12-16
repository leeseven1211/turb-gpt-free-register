<script setup lang="ts">
import type { AccountCellModel } from './presentation';

defineProps<{
  cell: AccountCellModel;
  stale: boolean;
}>();
</script>

<template>
  <template v-if="cell.kind === 'token'">
    <button
      v-if="cell.copyId"
      type="button"
      class="acc-v2-token-state"
      :data-copy-id="cell.copyId"
      :disabled="stale"
      :title="cell.title"
    >
      {{ cell.label }}
    </button>
    <span v-else-if="cell.missing" class="acc-v2-muted">{{ cell.label }}</span>
    <div v-else class="account-cell-lines">
      <div class="account-cell-line">
        <button
          type="button"
          :class="['acc-v2-token-state', `is-${cell.key}`]"
          data-account-copy-secret="access_token"
          :data-account-id="cell.accountId"
          :disabled="stale"
          :title="cell.title"
        >
          {{ cell.label }}
        </button>
      </div>
      <div v-if="cell.httpStatus" class="account-cell-line account-cell-line--sub">
        HTTP {{ cell.httpStatus }}
      </div>
    </div>
  </template>

  <div v-else-if="cell.kind === 'status_lines'" class="account-cell-lines">
    <div class="account-cell-line">
      <span :class="[cell.className, `is-${cell.display.style}`]" :title="cell.display.title || undefined">
        {{ cell.display.label }}
      </span>
    </div>
    <div
      v-if="cell.display.secondary"
      class="account-cell-line account-cell-line--sub"
      :title="cell.display.secondaryTitle || cell.display.secondary"
    >
      {{ cell.display.secondary }}
    </div>
  </div>

  <div v-else-if="cell.kind === 'plan'" class="account-cell-lines">
    <div class="account-cell-line">
      <span class="pill" :class="cell.pillClass" :data-accounts-tooltip="cell.tooltip" tabindex="0">
        {{ cell.text }}
      </span>
    </div>
  </div>

  <template v-else-if="cell.kind === 'quota'">
    <span v-if="cell.state === 'running'" class="pill status-running">{{ cell.label }}</span>
    <span
      v-else-if="cell.state === 'failed'"
      class="pill status-failed"
      :data-accounts-tooltip="cell.tooltip"
      tabindex="0"
    >
      {{ cell.label }}
    </span>
    <span
      v-else-if="cell.state === 'empty_success' || cell.state === 'unqueried'"
      class="acc-v2-muted"
      :data-accounts-tooltip="cell.tooltip"
      tabindex="0"
    >
      {{ cell.label }}
    </span>
    <div
      v-else
      class="quota-cell"
      :class="{ 'quota-cell--single': cell.singleLine }"
      :data-accounts-tooltip="cell.tooltip"
      tabindex="0"
    >
      <div v-for="(line, index) in cell.lines" :key="index" class="quota-cell-line">
        {{ line }}
      </div>
    </div>
  </template>

  <div v-else-if="cell.kind === 'promotion'" class="account-promotion-cell account-promotion-cell--plans">
    <span
      v-for="tag in cell.tags"
      :key="tag.plan"
      class="account-promotion-tag"
      :class="tag.toneClass"
      :data-promotion-plan="tag.plan"
      :data-accounts-tooltip="tag.tooltip"
      tabindex="0"
      :aria-label="tag.accessible"
    >
      <span class="account-promotion-label">{{ tag.label }}</span>
    </span>
  </div>

  <div
    v-else-if="cell.kind === 'totp'"
    class="account-cell-lines status-action-cell"
    :data-account-totp-cell="cell.accountId"
  >
    <div class="account-cell-line">
      <button
        v-if="cell.totpEnabled"
        type="button"
        :data-account-totp-copy="cell.accountId"
        :disabled="stale"
        title="获取并复制当前 6 位 TOTP 验证码"
      >
        复制
      </button>
      <span v-else-if="cell.manualImport" class="acc-v2-muted">已导入 2FA</span>
      <button
        v-else
        type="button"
        data-account-action="twofa"
        :data-account-id="cell.accountId"
        :disabled="stale || cell.deactivated"
        :title="cell.deactivated ? '账号已停用，无法补充 2FA' : '为该账号补充 Authenticator 2FA'"
      >
        补充
      </button>
    </div>
    <div v-if="cell.manualImport && cell.totpEnabled" class="account-cell-line account-cell-line--sub">
      已导入 2FA
    </div>
  </div>

  <div v-else-if="cell.kind === 'time'" class="account-cell-lines account-times-cell" :title="cell.tooltip">
    <div v-for="line in cell.lines" :key="line.label" class="account-cell-line">
      <span class="account-time-label">{{ line.label }}</span>
      <time :datetime="line.datetime">{{ line.display }}</time>
    </div>
  </div>
</template>
