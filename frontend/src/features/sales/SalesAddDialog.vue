<script setup lang="ts">
import type { SalesSource } from '../../api/sales';

defineProps<{
  sources: SalesSource[];
  sourceId: string;
  accountIds: string;
  busy: boolean;
}>();

const emit = defineEmits<{
  'update:sourceId': [string];
  'update:accountIds': [string];
  submit: [];
  close: [];
}>();
</script>

<template>
  <section class="sales-dialog" role="dialog" aria-modal="true" aria-labelledby="salesAddTitle">
    <header>
      <div>
        <h2 id="salesAddTitle">加入待售</h2>
        <p>只读取所选来源的账号摘要，不显示密码、Token 或完整交付材料。</p>
      </div>
      <button type="button" class="ui-button" @click="emit('close')">关闭</button>
    </header>
    <div class="sales-dialog-body">
      <label>
        账号来源
        <select
          :value="sourceId"
          @change="emit('update:sourceId', ($event.target as HTMLSelectElement).value)"
        >
          <option v-for="source in sources" :key="source.id" :value="source.id">{{ source.name }}</option>
        </select>
      </label>
      <label>
        账号 ID
        <input
          :value="accountIds"
          inputmode="numeric"
          placeholder="例如 1024,1025"
          @input="emit('update:accountIds', ($event.target as HTMLInputElement).value)"
        />
      </label>
    </div>
    <footer>
      <button type="button" class="ui-button" @click="emit('close')">取消</button>
      <button type="button" class="ui-button ui-button--primary" :disabled="busy" @click="emit('submit')">
        {{ busy ? '加入中…' : '加入待售' }}
      </button>
    </footer>
  </section>
</template>
