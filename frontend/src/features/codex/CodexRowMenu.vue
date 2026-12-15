<script setup lang="ts">
import { PopoverContent, PopoverPortal, PopoverRoot, PopoverTrigger } from 'reka-ui';
import type { CodexRow } from '../../api/codex';
import type { CodexAction } from './actions';

defineProps<{
  row: CodexRow;
  open: boolean;
  busy: boolean;
}>();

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
            :data-codex-reauthorize="row.filename"
            :disabled="busy"
            @click="emit('action', 'reauthorize', row)"
          >
            重跑授权
          </button>
          <button
            type="button"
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
