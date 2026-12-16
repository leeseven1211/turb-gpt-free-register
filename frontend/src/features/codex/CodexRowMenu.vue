<script setup lang="ts">
import { PopoverContent, PopoverPortal, PopoverRoot, PopoverTrigger } from 'reka-ui';
import type { CodexRow } from '../../api/codex';
import type { AccountToolbarCapabilities } from '../accounts/accountToolbar';
import type { CodexAction } from './actions';

const props = defineProps<{
  row: CodexRow;
  open: boolean;
  busy: boolean;
  capabilities?: AccountToolbarCapabilities;
}>();

const gate = (feature: string) => {
  const item = props.capabilities?.[feature];
  return item && item.enabled === false ? item : null;
};

const emit = defineEmits<{
  'update:open': [boolean];
  action: [CodexAction, CodexRow];
}>();
</script>

<template>
  <PopoverRoot :open="open" :modal="false" @update:open="emit('update:open', $event)">
    <PopoverTrigger as-child
      ><button type="button" class="ui-link" :aria-label="`更多操作 ${row.filename}`" :disabled="busy">
        更多
      </button></PopoverTrigger
    >
    <PopoverPortal
      ><PopoverContent
        class="cx-row-menu"
        :aria-label="`${row.email || row.filename} 的凭证详情与操作`"
        side="bottom"
        align="end"
        :side-offset="6"
        :collision-padding="10"
        hide-when-detached
      >
        <div class="cx-menu-actions" role="group" aria-label="凭证操作">
          <button
            type="button"
            :data-codex-download="row.filename"
            :disabled="busy"
            @click="emit('action', 'download', row)"
          >
            下载凭证
          </button>
          <button
            type="button"
            :class="{ 'feature-unavailable': Boolean(gate('codex_retry')) }"
            :data-feature="gate('codex_retry') ? 'codex_retry' : undefined"
            :aria-disabled="gate('codex_retry') ? 'true' : undefined"
            :title="
              gate('codex_retry') ? `不可用：${gate('codex_retry')?.reason || '缺少必要配置'}` : undefined
            "
            :data-codex-reauthorize="row.filename"
            :disabled="busy"
            @click="emit('action', 'reauthorize', row)"
          >
            重跑授权
          </button>
          <button
            type="button"
            :class="{ 'feature-unavailable': Boolean(gate('cpa_download')) }"
            :data-feature="gate('cpa_download') ? 'cpa_download' : undefined"
            :aria-disabled="gate('cpa_download') ? 'true' : undefined"
            :title="
              gate('cpa_download') ? `不可用：${gate('cpa_download')?.reason || '缺少必要配置'}` : undefined
            "
            :data-codex-download-cpa="row.filename"
            :disabled="busy"
            @click="emit('action', 'downloadCpa', row)"
          >
            从 CPA 下载
          </button>
          <button
            type="button"
            :data-codex-refresh-token="row.filename"
            :disabled="busy"
            @click="emit('action', 'refreshToken', row)"
          >
            刷新 OAuth Token
          </button>
          <button
            type="button"
            :class="{ 'feature-unavailable': Boolean(gate('sub2_upload')) }"
            :data-feature="gate('sub2_upload') ? 'sub2_upload' : undefined"
            :aria-disabled="gate('sub2_upload') ? 'true' : undefined"
            :title="
              gate('sub2_upload') ? `不可用：${gate('sub2_upload')?.reason || '缺少必要配置'}` : undefined
            "
            :data-codex-upload-sub2="row.filename"
            :disabled="busy"
            @click="emit('action', 'uploadSub2', row)"
          >
            上传 sub2api
          </button>
          <button
            v-if="Number(row.exported_count || 0) > 0"
            type="button"
            :data-codex-reset="row.filename"
            :disabled="busy"
            @click="emit('action', 'reset', row)"
          >
            重置标记
          </button>
          <button
            type="button"
            :data-codex-archive="row.filename"
            :data-archived="row.archived ? '0' : '1'"
            :disabled="busy"
            @click="emit('action', 'archive', row)"
          >
            {{ row.archived ? '恢复' : '归档' }}
          </button>
          <button
            type="button"
            class="cx-danger"
            :data-codex-delete="row.filename"
            :disabled="busy"
            @click="emit('action', 'delete', row)"
          >
            删除凭证
          </button>
        </div>
      </PopoverContent></PopoverPortal
    >
  </PopoverRoot>
</template>
