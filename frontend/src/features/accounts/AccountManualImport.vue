<script setup lang="ts">
import { ref } from 'vue';
import type { AccountImportReceipt } from '../../api/accounts';
import { useNativeDialog } from '../../shared/useNativeDialog';
import type { useAccountManualImport } from './useAccountManualImport';

const props = defineProps<{
  owner: ReturnType<typeof useAccountManualImport>;
  active: boolean;
}>();
const dialog = ref<HTMLDialogElement>();
useNativeDialog(
  dialog,
  () => props.owner.state.open,
  () => props.active,
);

const statusLabels: Record<string, string> = { imported: '已导入', duplicate: '已跳过', invalid: '无效' };
const statusClass = (status: string) => `is-${status}`;
const rowLabel = (row: AccountImportReceipt['rows'][number]) => statusLabels[row.status] || row.status;
function dismiss() {
  if (!props.owner.state.busy) props.owner.close();
}
</script>

<template>
  <button
    id="btnOpenAccountImport"
    type="button"
    class="ac-button ac-button--primary ac-import-entry"
    @click="owner.open"
  >
    批量导入账号
  </button>
  <dialog
    ref="dialog"
    class="ac-import-dialog"
    aria-labelledby="accountManualImportTitle"
    aria-describedby="accountManualImportDescription"
    :aria-busy="owner.state.busy"
    @cancel.prevent="dismiss"
    @click="$event.target === dialog && dismiss()"
  >
    <div class="ac-import-dialog__head">
      <div>
        <h2 id="accountManualImportTitle">批量导入账号</h2>
        <p id="accountManualImportDescription">每行一条：邮箱----密码----2FA密钥[----邮箱取码链接]</p>
      </div>
      <button
        id="btnCloseAccountImport"
        type="button"
        class="ac-button"
        :disabled="owner.state.busy"
        @click="owner.close"
      >
        关闭
      </button>
    </div>
    <div class="ac-import-dialog__body">
      <p class="ac-import-dialog__hint">
        前三项必填；缺少邮箱取码链接的行会标记为邮箱失效。已有账号和批内重复会跳过。
      </p>
      <p v-if="owner.state.error" class="ac-import-dialog__error" role="alert">{{ owner.state.error }}</p>
      <label class="ac-import-dialog__field">
        <span>账号内容</span>
        <textarea
          aria-label="账号内容"
          :value="owner.state.text"
          :disabled="owner.state.busy"
          placeholder="邮箱----密码----2FA密钥----邮箱取码链接"
          autocomplete="off"
          spellcheck="false"
          @input="owner.update(($event.target as HTMLTextAreaElement).value)"
        />
      </label>
      <section
        v-if="owner.state.result?.rows.length"
        class="ac-import-dialog__result"
        aria-label="逐行导入结果"
      >
        <ul class="ac-import-dialog__rows">
          <li v-for="row in owner.state.result.rows" :key="`${row.line}-${row.status}`">
            <span :class="['ac-import-dialog__status', statusClass(row.status)]">{{ rowLabel(row) }}</span>
            <span>第 {{ row.line }} 行</span>
            <span v-if="row.reason" class="ac-import-dialog__reason">{{ row.reason }}</span>
          </li>
        </ul>
      </section>
    </div>
    <div class="ac-import-dialog__foot">
      <button type="button" class="ac-button" :disabled="owner.state.busy" @click="owner.close">取消</button>
      <button
        id="btnSubmitAccountImport"
        type="button"
        class="ac-button ac-button--primary"
        :disabled="owner.state.busy || !owner.state.text.trim()"
        @click="owner.submit"
      >
        {{ owner.state.busy ? '导入中…' : '导入账号' }}
      </button>
    </div>
  </dialog>
</template>
