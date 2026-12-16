<script setup lang="ts">
import { computed } from 'vue';
import type { AccountPasswordAuthDisplay, AccountRenderRow } from './presentation';

const props = defineProps<{
  row: Pick<AccountRenderRow, 'id' | 'email_source' | 'has_account_password'>;
  remote: AccountPasswordAuthDisplay;
  disabled: boolean;
}>();
const manualImport = computed(
  () =>
    String(props.row.email_source || '')
      .trim()
      .toLowerCase() === 'manual_import',
);
const copyTitle = computed(() =>
  manualImport.value
    ? '手动导入资料已保存；点击复制账号密码。本地材料不代表远端已验证。'
    : '本地已保存；点击复制账号密码。本地保存不代表远端已接受。',
);
const remoteTitle = computed(
  () => `最近远端密码结果：${props.remote.label}；最近一次有记录的认证结果，不代表当前密码或登录态仍有效。`,
);
</script>

<template>
  <div class="ac-password-cell">
    <div class="account-cell-lines">
      <div class="account-cell-line">
        <button
          v-if="row.has_account_password"
          type="button"
          class="acc-v2-token-copy"
          data-account-copy-secret="account_password"
          :data-account-id="row.id"
          :title="copyTitle"
          :disabled="disabled"
        >
          复制
        </button>
        <span v-else class="acc-v2-muted">{{ manualImport ? '已导入密码' : '本地未保存' }}</span>
      </div>
      <div v-if="manualImport && row.has_account_password" class="account-cell-line account-cell-line--sub">
        已导入密码
      </div>
      <div class="account-cell-line account-cell-line--sub">
        <span :title="remoteTitle">{{ remote.cellLabel }}</span>
      </div>
    </div>
  </div>
</template>
