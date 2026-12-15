<script setup lang="ts">
import { ref } from 'vue';
import type { SalesApi, SalesSource } from '../../api/sales';

const props = defineProps<{
  api: SalesApi;
  sources: SalesSource[];
  notify: (message: string) => void;
}>();

const emit = defineEmits<{
  metaChanged: [];
}>();

const editingSourceId = ref<string | null>(null);
const sourceDraft = ref<Partial<SalesSource>>(defaultDraft());

function defaultDraft(): Partial<SalesSource> {
  return { id: '', name: '', kind: 'remote', base_url: '', auth_env: '', enabled: true };
}

function editSource(source: SalesSource) {
  editingSourceId.value = source.id;
  sourceDraft.value = { ...source };
}

function resetSourceDraft() {
  editingSourceId.value = null;
  sourceDraft.value = defaultDraft();
}

async function saveSource() {
  if (!sourceDraft.value.id || !sourceDraft.value.name) {
    props.notify('请填写来源 ID 和名称。');
    return;
  }
  const draft = sourceDraft.value;
  const payload: Partial<SalesSource> = {
    id: editingSourceId.value || draft.id,
    name: draft.name,
    kind: draft.kind,
    base_url: draft.base_url || '',
    auth_env: draft.auth_env || '',
    enabled: draft.enabled !== false,
  };
  try {
    await props.api.saveSource(payload);
    props.notify('来源已保存。');
    emit('metaChanged');
    resetSourceDraft();
  } catch (cause) {
    props.notify(cause instanceof Error ? cause.message : '来源保存失败，请重试。');
  }
}
</script>

<template>
  <div class="sales-config-list">
    <article v-for="source in sources" :key="source.id">
      <strong>{{ source.name }}</strong>
      <span>
        {{ source.id }} · {{ source.kind === 'remote' ? '远端' : '本地' }} ·
        {{ source.enabled ? '已启用' : '未启用' }} · Auth
        {{ source.auth_configured ? '已配置' : '缺失' }}
      </span>
      <button type="button" class="ui-link" @click="editSource(source)">编辑</button>
    </article>
  </div>
  <div class="sales-form-grid">
    <label>
      来源 ID
      <input v-model="sourceDraft.id" placeholder="oracle" :disabled="!!editingSourceId" />
    </label>
    <label>来源名称<input v-model="sourceDraft.name" /></label>
    <label>基础地址<input v-model="sourceDraft.base_url" /></label>
    <label>Auth 环境变量<input v-model="sourceDraft.auth_env" placeholder="ORACLE_SALES_AUTH" /></label>
    <label>
      来源类型
      <select v-model="sourceDraft.kind">
        <option value="local">本地</option>
        <option value="remote">远端</option>
      </select>
    </label>
    <label class="sales-check"><input v-model="sourceDraft.enabled" type="checkbox" />启用来源</label>
    <button type="button" class="ui-button ui-button--primary" @click="saveSource">
      {{ editingSourceId ? '保存修改' : '保存来源' }}
    </button>
    <button v-if="editingSourceId" type="button" class="ui-link" @click="resetSourceDraft">新建来源</button>
  </div>
</template>
